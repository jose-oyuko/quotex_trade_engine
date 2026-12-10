"""Other ways of trading a session's market, simulated beside it (decisions D-92, D-93). No order
is sent.

**Same rules, by construction.** Each simulation runs on a `SessionScheduler` of its own, so when
pairs open, targets, the number of pairs at once, the window, breakout trading and stopping are the
very code the real run uses. What differs is what is behind it: a bus of its own that reaches
nothing, no risk limits, and in place of the chain manager `_VirtualChains`, which runs the engine's
own `Chain` and lets the prices decide each trade. Nothing here can place an order.

**A trade is decided from the prices.** On Deriv (D-82) the entry is the first price after the
start second and the exit the latest at or before the end, the start plus the trade length. A
broker that says otherwise (`TradePricing`: Quotex ends a trade at the next whole candle, D-93) is
asked where each trade's prices are. The prices are the live stream's; what it missed is read from
Deriv's public history (Quotex has none). A trade whose prices cannot be had ends its chain, never
a guess.

**The same moments as the real run.** A simulated trade takes the moment and the payout of the
real trade of the same candle, leg and step when there is one; otherwise the delays measured on
this run's real trades, to begin with those measured on the owner's own trades of that broker. The
rule is also applied to every real trade, and how often it agrees with the broker's answer is shown
with the results.
"""

from __future__ import annotations

import asyncio
import math
from bisect import bisect_right
from collections.abc import Awaitable, Callable, Coroutine
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal
from statistics import median
from typing import Any
from uuid import UUID

import structlog

from app.backtest.replay import CENT, Prices, wins
from app.brokers.base import PricedTrade, PriceStream, TradeOutcome, TradePricing
from app.brokers.errors import BrokerError
from app.brokers.history import PriceHistory
from app.core.clock import Clock
from app.core.tasks import TaskSupervisor
from app.domain.enums import (
    Broker,
    ChainStatus,
    Direction,
    RunEndReason,
    RunState,
    TradeStatus,
)
from app.domain.ids import new_id
from app.domain.records import (
    SessionRunRecord,
    SimulationRecord,
    SimulationSpec,
    SimulationTradeRecord,
    TradeRecord,
)
from app.engine.chain import Chain, ChainSpec
from app.events.bus import EventBus
from app.events.types import (
    ChainEnded,
    Event,
    SessionRunChanged,
    SimulationChanged,
    SimulationTraded,
    TradeSettled,
)
from app.sessions.scheduler import Brokers, SessionConfig, SessionScheduler
from app.signals.models import Signal

log = structlog.get_logger()

# Measured on the owner's real demo trades (1,587 on Deriv, 305 on Quotex); used until this run has
# real trades of its own.
ORDER_DELAY_S = 0.6  # Deriv: from deciding a pair to the contract's start
STEP_GAP_S = 2.4  # Deriv: from a trade's end to the next step's start
QUOTEX_ORDER_DELAY_S = 1.8  # Quotex: to the acknowledgement (one order at a time, D-27)
QUOTEX_STEP_GAP_S = 0.95
SAME_MOMENT_S = 10  # a real trade that started this close to ours is the same moment
LONGEST_DELAY_S = 30  # a delay or gap outside 0..30 s is not how orders go: not learnt from
PRICE_PATIENCE_S = 15.0  # how long the price that ends a trade is waited for on the stream
HISTORY_TIMEOUT_S = 20.0
START_SLACK_S = 2  # a first trade may begin this long before the first price seen (no history)
GAP_S = 20  # a longer silence on the stream: prices may be missing
KEEP_S = 6 * 3600  # prices held in memory (the longest trade is 4 hours)

type Sleeper = Callable[[float], Awaitable[None]]
type Pricing = Callable[[float, int], PricedTrade]


def deriv_pricing(acked_at: float, duration_s: int) -> PricedTrade:
    """Deriv's rule (D-82): the entry is the first price after the start second, the exit the latest
    at the start plus the length."""
    start = math.floor(acked_at)
    return PricedTrade(start, start + duration_s, float(start + duration_s))


class PriceTape:
    """The prices of one asset as they arrive, and which stretches of time are complete."""

    def __init__(
        self,
        asset: str,
        *,
        stream: PriceStream | None,
        connected_since: Callable[[], datetime | None],
        history: PriceHistory | None,
        clock: Clock,
        sleep: Sleeper,
    ) -> None:
        self._asset = asset
        self._connected_since = connected_since
        self._history = history
        self._clock = clock
        self._sleep = sleep
        self._times: list[int] = []
        self._quotes: list[float] = []
        self._covered: list[tuple[int, int]] = []
        self._connection: datetime | None = None
        self._arrived = asyncio.Event()
        self._unwatch = None if stream is None else stream.watch_prices(asset, self._on_price)

    def close(self) -> None:
        if self._unwatch is not None:
            self._unwatch()
            self._unwatch = None

    def _on_price(self, epoch: int, quote: float) -> None:
        if self._times and epoch <= self._times[-1]:
            return
        connection = self._connected_since()
        if (
            not self._covered
            or connection != self._connection  # connected again: prices were missed
            or epoch - self._times[-1] > GAP_S
        ):
            self._covered.append((epoch, epoch))
        else:
            self._covered[-1] = (self._covered[-1][0], epoch)
        self._connection = connection
        self._times.append(epoch)
        self._quotes.append(quote)
        self._forget(epoch - KEEP_S)
        self._arrived.set()

    def _forget(self, before: int) -> None:
        if self._times[0] >= before - 600:  # not worth shifting the lists for a few prices
            return
        keep = next(i for i, t in enumerate(self._times) if t >= before)
        del self._times[:keep]
        del self._quotes[:keep]
        first = self._times[0]
        self._covered = [(max(a, first), b) for a, b in self._covered if b >= first]

    async def entry_exit(self, start: int, end: int) -> tuple[float, float] | None:
        """The entry and exit of a trade from `start` to `end`, waiting for its end to be seen.
        None when the prices cannot be had."""
        deadline = end + PRICE_PATIENCE_S
        while not (self._times and self._times[-1] >= end):
            left = deadline - self._clock.now().timestamp()
            if left <= 0:
                break
            self._arrived.clear()
            await _first_of(self._sleep(left), self._arrived.wait())
        found = Prices(self._times, self._quotes, self._covered).entry_exit(start, end)
        if found is None:
            found = self._at_the_start(start, end)
        return found if found is not None else await self._from_history(start, end)

    def _at_the_start(self, start: int, end: int) -> tuple[float, float] | None:
        """Without a history to fill the gap, a trade that begins a moment before the first price
        was seen (the run's first trade: the real order is acknowledged a second or two after the
        decision, and the prices are followed from the decision) takes that first price as its
        entry, at most `START_SLACK_S` late."""
        if self._history is not None or not self._covered:
            return None
        first, last = self._covered[0]
        if not first - START_SLACK_S <= start < first or last < end:
            return None
        return self._quotes[0], self._quotes[bisect_right(self._times, end) - 1]

    async def _from_history(self, start: int, end: int) -> tuple[float, float] | None:
        if self._history is None:
            return None
        try:
            async with asyncio.timeout(HISTORY_TIMEOUT_S), self._history.open() as feed:
                first = await feed.page(
                    self._asset, start=start + 1, end=min(end, start + 600), count=5000
                )
                last = await feed.page(
                    self._asset, start=max(start + 1, end - 600), end=end, count=1
                )
        except (BrokerError, TimeoutError) as exc:
            log.warning("simulation_prices_failed", asset=self._asset, error=str(exc)[:200])
            return None
        if not first.times or not last.times:
            return None
        return first.quotes[0], last.quotes[-1]


def _learn(measured: list[float], seconds: float) -> None:
    if 0 <= seconds <= LONGEST_DELAY_S:
        measured.append(seconds)


class RealTrades:
    """What the real run's trades say about timing and payout."""

    def __init__(
        self,
        duration_s: int,
        pricing: Pricing = deriv_pricing,
        *,
        order_delay_s: float = ORDER_DELAY_S,
        step_gap_s: float = STEP_GAP_S,
    ) -> None:
        self._duration = duration_s
        self._pricing = pricing
        self._default_delay = order_delay_s
        self._default_gap = step_gap_s
        self._legs: dict[UUID, tuple[int, Direction, float]] = {}  # chain -> candle, way, decided
        # candle, way, step -> when the broker acknowledged it (this PC's clock)
        self._starts: dict[tuple[int, Direction, int], float] = {}
        self._payouts: dict[tuple[int, Direction, int], int] = {}
        self._delays: list[float] = []
        self._gaps: list[float] = []
        self.win_ratio: Decimal | None = None  # what a real win last paid, per unit staked

    def candle(self, moment: datetime) -> int:
        return int(moment.timestamp() // self._duration) * self._duration

    def leg(self, chain_id: UUID, origin: Direction, decided: datetime) -> None:
        self._legs[chain_id] = (self.candle(decided), origin, decided.timestamp())

    def opened(self, trade: TradeRecord) -> None:
        leg = self._legs.get(trade.chain_id)
        if leg is None or trade.opened_at is None:
            return
        candle, origin, decided = leg
        opened = trade.opened_at.timestamp()
        key = (candle, origin, trade.step)
        self._starts[key] = opened
        if trade.payout_pct is not None:
            self._payouts[key] = trade.payout_pct
        if trade.step == 0:
            _learn(self._delays, opened - decided)
        elif (before := self._starts.get((candle, origin, trade.step - 1))) is not None:
            _learn(self._gaps, opened - self._pricing(before, self._duration).ends_at)

    def settled(self, trade: TradeRecord) -> None:
        if trade.status is TradeStatus.WON and trade.profit is not None and trade.stake > 0:
            self.win_ratio = trade.profit / trade.stake

    def find(
        self, candle: int, origin: Direction, step: int, expected: float
    ) -> tuple[float, int | None] | None:
        """When the broker acknowledged the real trade of the same moment (this PC's clock), and
        its payout, if there is one."""
        key = (candle, origin, step)
        start = self._starts.get(key)
        if start is None or abs(start - expected) > SAME_MOMENT_S:
            return None
        return start, self._payouts.get(key)

    @property
    def order_delay(self) -> float:
        return median(self._delays) if self._delays else self._default_delay

    @property
    def step_gap(self) -> float:
        return median(self._gaps) if self._gaps else self._default_gap


class _NoLimits:
    """A simulation is held by no kill switch of its own and no risk limit: the real run's
    scheduler stops it when the owner stops things."""

    kill_switch = False

    def signal_block_reason(self, group_id: int) -> str | None:
        return None


class _OwnBus(EventBus):
    """A simulation's private bus: it reaches nothing outside. The run records of its scheduler
    are handed to the simulation as they are published."""

    def __init__(self, on_run: Callable[[SessionRunRecord], None]) -> None:
        super().__init__()
        self._on_run = on_run

    def publish(self, event: Event) -> None:
        if isinstance(event, SessionRunChanged):
            self._on_run(event.run)
        super().publish(event)


@dataclass(slots=True)
class _Shadow:
    """One simulated way of trading."""

    record: SimulationRecord
    config: SessionConfig
    bus: _OwnBus = field(init=False)
    scheduler: SessionScheduler = field(init=False)
    chains: _VirtualChains = field(init=False)


class _VirtualChains:
    """Stands where the chain manager stands for a simulation's scheduler."""

    def __init__(self, simulation: Simulation, shadow: _Shadow) -> None:
        self._simulation = simulation
        self._shadow = shadow
        self._chains: dict[UUID, Chain] = {}
        self.tasks: set[asyncio.Task[None]] = set()

    def active_chains(self, group_id: int | None = None) -> list[Chain]:
        return list(self._chains.values())

    def open_session_chain(self, signal: Signal, *, run_id: UUID, pair_no: int) -> UUID | None:
        settings, session = self._shadow.config.settings, self._shadow.config.session
        chain = Chain(
            ChainSpec(
                id=new_id(),
                group_id=session.group_id,
                signal_id=signal.id,
                asset=signal.asset,
                origin_direction=signal.direction,
                duration_s=signal.duration_s,
                account_type=self._simulation.run.account_type,
                strategy=settings.strategy,
                base_stake=settings.base_stake,
                multipliers=settings.multipliers,
                max_steps=settings.max_steps,
                session_run_id=run_id,
                pair_no=pair_no,
                broker=session.broker,
                custom_pattern=settings.custom_pattern,
            ),
            signal.received_at,
        )
        self._chains[chain.id] = chain
        task = self._simulation.spawn(self._play(chain, signal.received_at))
        self.tasks.add(task)
        task.add_done_callback(self.tasks.discard)
        return chain.id

    async def _play(self, chain: Chain, opened_at: datetime) -> None:
        try:
            await self._steps(chain, opened_at)
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("simulation_chain_failed", simulation=self._shadow.record.number)
            if chain.active:
                chain.fail("internal error", self._simulation.now())
        self._chains.pop(chain.id, None)
        self._simulation.chain_over(self._shadow, chain)
        # Without the pair's number: no order was refused here, so no pair is "lopsided".
        record = replace(chain.to_record(), pair_no=None)
        self._shadow.bus.publish(ChainEnded(occurred_at=self._simulation.now(), chain=record))

    async def _steps(self, chain: Chain, opened_at: datetime) -> None:
        simulation, duration = self._simulation, chain.spec.duration_s
        real = simulation.real
        candle = real.candle(opened_at)
        decided, delay = opened_at.timestamp(), real.order_delay
        payout: int | None = None
        while True:
            plan = chain.plan()
            expected = decided + delay
            payout = simulation.payout(chain) or payout
            # Wait for the end before asking for the real trade: it is known long before then.
            await simulation.wait_until(simulation.price(expected, duration).ends_at)
            same = real.find(candle, chain.spec.origin_direction, plan.step, expected)
            acked = expected if same is None else same[0]
            priced = simulation.price(acked, duration)
            await simulation.wait_until(priced.ends_at)  # only if the real trade came later
            found = await simulation.entry_exit(priced.entry_after, priced.exit_at)
            ratio = simulation.win_ratio(payout if same is None or same[1] is None else same[1])
            if found is None:
                chain.fail("no price data", simulation.now())
                return
            if ratio is None:
                chain.fail("the payout is not known", simulation.now())
                return
            entry, exit_ = found
            won = wins(plan.direction, entry, exit_)
            profit = (
                (plan.stake * ratio).quantize(CENT, rounding=ROUND_HALF_UP) if won else -plan.stake
            )
            chain.mark_open(simulation.now())
            self._book(
                chain, plan.step, plan.direction, plan.stake, acked, found, profit, same is not None
            )
            outcome = TradeOutcome.WON if won else TradeOutcome.LOST
            if chain.apply_result(outcome, simulation.now()) is None:
                return
            decided, delay = priced.ends_at, real.step_gap

    def _book(
        self,
        chain: Chain,
        step: int,
        direction: Direction,
        stake: Decimal,
        acked: float,
        found: tuple[float, float],
        profit: Decimal,
        real_timing: bool,
    ) -> None:
        simulation, shadow = self._simulation, self._shadow
        now = simulation.now()
        simulation.traded(
            shadow,
            SimulationTradeRecord(
                id=new_id(),
                simulation_id=shadow.record.id,
                pair_no=chain.spec.pair_no or 0,
                origin=chain.spec.origin_direction,
                step=step,
                direction=direction,
                stake=stake,
                started_at=datetime.fromtimestamp(math.floor(acked), UTC),
                entry=found[0],
                exit=found[1],
                profit=profit,
                real_timing=real_timing,
            ),
        )
        # For the simulation's own scheduler only: it adds up the profit and applies the targets.
        shadow.bus.publish(
            TradeSettled(
                occurred_at=now,
                trade=TradeRecord(
                    id=new_id(),
                    chain_id=chain.id,
                    group_id=chain.group_id,
                    step=step,
                    asset=chain.spec.asset,
                    direction=direction,
                    duration_s=chain.spec.duration_s,
                    stake=stake,
                    account_type=chain.spec.account_type,
                    status=TradeStatus.WON if profit > 0 else TradeStatus.LOST,
                    created_at=now,
                    profit=profit,
                    broker=chain.spec.broker,
                ),
            )
        )


class Simulation:
    """The simulations beside one real run. It outlives the run when the run stops early on its
    own target: each simulation ends by its own rules."""

    def __init__(
        self,
        config: SessionConfig,
        run: SessionRunRecord,
        first_at: datetime,
        *,
        brokers: Brokers,
        history: PriceHistory | None,
        bus: EventBus,
        clock: Clock,
        tasks: TaskSupervisor,
        sleep: Sleeper,
        tick_s: float,
    ) -> None:
        session = config.session
        self.run = run
        self._config = config
        self._brokers = brokers
        self._bus = bus
        self._clock = clock
        self._tasks = tasks
        self._sleep = sleep
        self._run_over = False
        self._closed = False
        self._checks: set[asyncio.Task[None]] = set()
        self._checked = 0
        self._agreed = 0
        adapter = brokers.adapter(session.broker)
        self._pricing: Pricing = (
            adapter.price_trade if isinstance(adapter, TradePricing) else deriv_pricing
        )
        quotex = session.broker is Broker.QUOTEX
        self.real = RealTrades(
            session.duration_s,
            self._pricing,
            order_delay_s=QUOTEX_ORDER_DELAY_S if quotex else ORDER_DELAY_S,
            step_gap_s=QUOTEX_STEP_GAP_S if quotex else STEP_GAP_S,
        )
        # Deriv's public history holds Deriv's prices only: a Quotex asset has none to fall back on
        history = history if session.broker is Broker.DERIV else None
        self._tape = PriceTape(
            session.asset,
            stream=adapter if isinstance(adapter, PriceStream) else None,
            connected_since=lambda: None if adapter is None else adapter.connected_since,
            history=history,
            clock=clock,
            sleep=sleep,
        )
        self._shadows: list[_Shadow] = []
        for number, spec in enumerate(session.simulations, start=1):
            shadow = self._shadow(number, spec, history, tick_s)
            self._shadows.append(shadow)
            self._publish(shadow)
            shadow.scheduler.start(schedule=False)
            shadow.scheduler.run_window(shadow.config, first_at=first_at, window_end=run.window_end)

    def _shadow(
        self, number: int, spec: SimulationSpec, history: PriceHistory | None, tick_s: float
    ) -> _Shadow:
        session = self._config.session
        now = self._clock.now()
        config = SessionConfig(
            replace(
                session,
                name=f"{session.name} (simulation {number})",
                opens=spec.opens,
                simulations=(),
            ),
            replace(
                self._config.settings,
                strategy=spec.strategy,
                base_stake=spec.base_stake,
                max_steps=spec.max_steps,
                multipliers=spec.multipliers,
                custom_pattern=spec.custom_pattern,
            ),
        )
        shadow = _Shadow(
            record=SimulationRecord(
                id=new_id(),
                run_id=self.run.id,
                session_id=config.id,
                number=number,
                strategy=spec.strategy,
                base_stake=spec.base_stake,
                max_steps=spec.max_steps,
                multipliers=spec.multipliers,
                opens=spec.opens,
                custom_pattern=spec.custom_pattern,
                state=RunState.RUNNING,
                started_at=now,
                updated_at=now,
            ),
            config=config,
        )
        shadow.bus = _OwnBus(lambda run: self._run_changed(shadow, run))
        shadow.chains = _VirtualChains(self, shadow)
        shadow.scheduler = SessionScheduler(
            manager=shadow.chains,
            guard=_NoLimits(),
            executor=self._brokers,
            bus=shadow.bus,
            clock=self._clock,
            tasks=self._tasks,
            sleep=self._sleep,
            tick_s=tick_s,
            price_history=history,
        )
        return shadow

    # --- what the real run's scheduler tells it ---

    def leg(self, chain_id: UUID, origin: Direction, decided: datetime) -> None:
        self.real.leg(chain_id, origin, decided)

    def real_opened(self, trade: TradeRecord) -> None:
        self.real.opened(trade)

    def real_settled(self, trade: TradeRecord) -> None:
        self.real.settled(trade)
        if trade.opened_at is None or trade.status not in (TradeStatus.WON, TradeStatus.LOST):
            return
        task = self.spawn(self._check(trade, trade.opened_at))
        self._checks.add(task)
        task.add_done_callback(self._check_done)

    def real_run_ended(self, run: SessionRunRecord) -> None:
        self.run = run
        self._run_over = True
        self._wind_up()

    def stop(self, reason: RunEndReason) -> None:
        """No new simulated pairs; the chains already running finish, as a real run's do."""
        for shadow in self._shadows:
            if shadow.scheduler.active_run_of(shadow.config.id) is not None:
                shadow.scheduler.stop_run(shadow.config.id, reason)

    async def close(self) -> None:
        """The engine stops: end everything now. Running simulated chains are dropped."""
        self._closed = True
        pending = [*self._checks, *(t for s in self._shadows for t in s.chains.tasks)]
        for task in pending:
            task.cancel()
        if pending:
            await asyncio.gather(*pending, return_exceptions=True)
        for shadow in self._shadows:
            await shadow.scheduler.stop()
        self._tape.close()

    # --- what the dashboard asks ---

    @property
    def finished(self) -> bool:
        return self._closed or (
            self._run_over
            and not self._checks
            and all(s.record.state is RunState.ENDED for s in self._shadows)
        )

    def records(self) -> list[SimulationRecord]:
        return [shadow.record for shadow in self._shadows]

    # --- what its virtual chains ask ---

    def spawn(self, coroutine: Coroutine[Any, Any, None]) -> asyncio.Task[None]:
        return self._tasks.spawn(coroutine, name="session-simulation")

    def now(self) -> datetime:
        return self._clock.now()

    async def wait_until(self, epoch: float) -> None:
        while (left := epoch - self._clock.now().timestamp()) > 0:
            await self._sleep(left)

    def price(self, acked_at: float, duration_s: int) -> PricedTrade:
        """Where the prices of a trade the broker acknowledged at `acked_at` are read."""
        return self._pricing(acked_at, duration_s)

    async def entry_exit(self, start: int, end: int) -> tuple[float, float] | None:
        return await self._tape.entry_exit(start, end)

    def payout(self, chain: Chain) -> int | None:
        adapter = self._brokers.adapter(chain.spec.broker)
        if adapter is None:
            return None
        try:
            return adapter.payout(chain.spec.asset, chain.spec.duration_s // 60)
        except BrokerError:
            return None

    def win_ratio(self, payout_pct: int | None) -> Decimal | None:
        """What a win pays per unit staked: a real win's own figure (the percent is rounded
        down), else the percent."""
        if self.real.win_ratio is not None:
            return self.real.win_ratio
        return None if payout_pct is None else Decimal(payout_pct) / 100

    def traded(self, shadow: _Shadow, trade: SimulationTradeRecord) -> None:
        record = shadow.record
        shadow.record = replace(
            record,
            trades=record.trades + 1,
            trades_won=record.trades_won + (1 if trade.profit > 0 else 0),
        )
        self._bus.publish(SimulationTraded(occurred_at=self.now(), trade=trade))

    def chain_over(self, shadow: _Shadow, chain: Chain) -> None:
        record = shadow.record
        won = chain.status is ChainStatus.COMPLETED
        lost = chain.status is ChainStatus.EXHAUSTED
        shadow.record = replace(
            record,
            chains_won=record.chains_won + (1 if won else 0),
            chains_lost=record.chains_lost + (1 if lost else 0),
            chains_cut=record.chains_cut + (0 if won or lost else 1),
        )
        self._publish(shadow)

    # --- internals ---

    def _run_changed(self, shadow: _Shadow, run: SessionRunRecord) -> None:
        shadow.record = replace(
            shadow.record,
            state=run.state,
            pairs_opened=run.pairs_opened,
            rounds_skipped=run.rounds_skipped,
            profit=run.profit,
            ended_at=run.ended_at,
            end_reason=run.end_reason,
            note=run.note,
        )
        self._publish(shadow)
        if run.state is RunState.ENDED:
            self._wind_up()

    def _publish(self, shadow: _Shadow) -> None:
        now = self._clock.now()
        shadow.record = replace(
            shadow.record, updated_at=now, checked=self._checked, agreed=self._agreed
        )
        self._bus.publish(SimulationChanged(occurred_at=now, simulation=shadow.record))

    async def _check(self, trade: TradeRecord, opened_at: datetime) -> None:
        priced = self.price(opened_at.timestamp(), trade.duration_s)
        found = await self._tape.entry_exit(priced.entry_after, priced.exit_at)
        if found is None:
            return
        self._checked += 1
        self._agreed += wins(trade.direction, *found) == (trade.status is TradeStatus.WON)
        for shadow in self._shadows:
            self._publish(shadow)

    def _check_done(self, task: asyncio.Task[None]) -> None:
        self._checks.discard(task)
        self._wind_up()

    def _wind_up(self) -> None:
        """Once nothing is left to do, let go of the price stream and the schedulers."""
        if self.finished and not self._closed:
            self.spawn(self.close())


async def _first_of(*waits: Awaitable[object]) -> None:
    futures = [asyncio.ensure_future(w) for w in waits]
    try:
        await asyncio.wait(futures, return_when=asyncio.FIRST_COMPLETED)
    finally:
        for future in futures:
            if not future.done():
                future.cancel()
        await asyncio.gather(*futures, return_exceptions=True)
