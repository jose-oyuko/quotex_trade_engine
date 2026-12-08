"""SessionScheduler: opens the pairs of the trading sessions on their schedule (D-71 to D-73).

It works *before* the order path: on a timer it decides that a pair is due, checks that both orders
could be sent, and hands the two legs (a CALL and a PUT on the session's asset) to `ChainManager`
as signals of the session's hidden group. From there they are ordinary chains: the same risk
guard, executor and adapter, and nothing was added to the fast path. Each session trades on its
own broker (decision D-75); the checks before a pair ask that broker.

    window opens -> round: check -> open the pair -> both chains end -> pause -> next candle
                      |  a check fails: skip the round, retry at the next candle
                      '- a stop reason (window end, a target, Stop...): no more pairs; the
                         chains already running finish; then the run is `ended`

A session that opens **after a breakout** (decision D-90) asks its `TrendWatch` before each round:
only while a trend is on does a pair open; otherwise the run waits for the next candle, and its
note says what the market is doing. Everything else is the same.

Several sessions may run at once (decision D-91), each with its own run, targets and counters; one
session has at most one run. They share the account, so the kill switch and the account's limits are
over all of them. After a restart a run whose window is still open carries on (decision D-79,
which amends D-73): its counters are read back, its chains that the manager carried on stay its
own, and the rounds missed while the application was down count as skipped. A run that cannot carry
on (its window ended, the kill switch, the session switched off...) ends as `interrupted`.
A session may have **simulations** (decision D-92): other ways of trading the same market, which
place no orders. The scheduler tells them what its real run does and stops them when the owner
stops things; `app/sessions/simulate.py` runs each on a scheduler of this class with nothing real
behind it, which is why what it needs is described by the small protocols below.

All waiting goes through the injected `sleep` and the injected clock, so tests drive time by hand.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from typing import Any, Protocol
from uuid import UUID

import structlog

from app.brokers.base import BrokerAdapter, ConnectionState, PriceStream
from app.brokers.errors import BrokerError
from app.brokers.history import PriceHistory
from app.core.clock import Clock
from app.core.tasks import TaskSupervisor
from app.domain.enums import (
    RESULT_TRADE_STATUSES,
    AccountType,
    Broker,
    ChainStatus,
    Direction,
    OpenRule,
    RunEndReason,
    RunState,
    SessionMode,
    SignalStatus,
)
from app.domain.ids import new_id
from app.domain.records import (
    GroupSettingsRecord,
    SessionRecord,
    SessionRunRecord,
    SignalRecord,
    SimulationRecord,
    TradeRecord,
)
from app.engine.chain import Chain
from app.engine.errors import (
    BrokerOffError,
    NoActiveRunError,
    SessionNotLoadedError,
    SessionRunActiveError,
)
from app.engine.risk import KEY_KILL_SWITCH
from app.events.bus import EventBus, OverflowPolicy, Subscription, SubscriptionClosedError
from app.events.types import (
    ChainEnded,
    Event,
    SessionRunChanged,
    SettingChanged,
    SignalReceived,
    SimulationChanged,
    TradeOpened,
    TradeSettled,
)
from app.market.watch import MarketNow
from app.sessions.schedule import (
    SEARCH_DAYS,
    Window,
    next_boundary,
    window_length,
    windows_between,
)
from app.sessions.trend import TrendWatch
from app.signals.models import Signal

log = structlog.get_logger()

type Sleeper = Callable[[float], Awaitable[None]]

TICK_S = 30.0  # the longest a wait lasts before the situation is looked at again
PREPARE_S = 60.0  # the asset is made ready this long before a window opens
PREPARE_TIMEOUT_S = 20.0
START_GRACE_S = 5.0  # a window whose start passed this recently is still started
ALIGN_GRACE_S = 5.0  # an order placed this soon after a candle began counts as on its boundary
DRAIN_ATTEMPTS = 200  # turns of the event loop given to the event consumer before a run ends


@dataclass(slots=True, frozen=True)
class SessionConfig:
    """A session with the strategy settings of its hidden group, as the scheduler needs them."""

    session: SessionRecord
    settings: GroupSettingsRecord

    @property
    def id(self) -> int:
        if self.session.id is None:
            raise ValueError("the session has not been stored yet (no id)")
        return self.session.id


class Chains(Protocol):
    """What the scheduler asks of the chain manager."""

    def open_session_chain(self, signal: Signal, *, run_id: UUID, pair_no: int) -> UUID | None: ...

    def active_chains(self, group_id: int | None = None) -> Sequence[Chain]: ...


class Guard(Protocol):
    @property
    def kill_switch(self) -> bool: ...

    def signal_block_reason(self, group_id: int) -> str | None: ...


class Brokers(Protocol):
    """What the scheduler asks of the executor: it never sends an order itself."""

    @property
    def account_type(self) -> AccountType: ...

    def adapter(self, broker: Broker) -> BrokerAdapter | None: ...

    def is_off(self, broker: Broker) -> bool: ...


class Simulating(Protocol):
    """The simulations beside one run (`app/sessions/simulate.py`)."""

    @property
    def run(self) -> SessionRunRecord: ...

    @property
    def finished(self) -> bool: ...

    def records(self) -> list[SimulationRecord]: ...

    def leg(self, chain_id: UUID, origin: Direction, decided: datetime) -> None: ...

    def real_opened(self, trade: TradeRecord) -> None: ...

    def real_settled(self, trade: TradeRecord) -> None: ...

    def real_run_ended(self, run: SessionRunRecord) -> None: ...

    def stop(self, reason: RunEndReason) -> None: ...

    async def close(self) -> None: ...


type SimulationFactory = Callable[[SessionConfig, SessionRunRecord, datetime], Simulating]


@dataclass(slots=True)
class _Run:
    record: SessionRunRecord
    cfg: SessionConfig
    first_at: datetime
    window_end: datetime
    stop_reason: RunEndReason | None = None
    chains: dict[UUID, int] = field(default_factory=dict)  # running chains -> their pair number
    legs: dict[int, int] = field(default_factory=dict)  # pair number -> legs opened
    refused_legs: dict[int, int] = field(default_factory=dict)  # pair -> legs refused at step 0
    changed: asyncio.Event = field(default_factory=asyncio.Event)
    task: asyncio.Task[Any] | None = None
    watch: TrendWatch | None = None  # a session that opens after a breakout
    said: str | None = None  # what the market was last said to be doing
    simulation: Simulating | None = None  # other ways of trading, simulated beside it

    @property
    def stopping(self) -> bool:
        return self.stop_reason is not None


class SessionScheduler:
    def __init__(
        self,
        *,
        manager: Chains,
        guard: Guard,
        executor: Brokers,
        bus: EventBus,
        clock: Clock,
        tasks: TaskSupervisor,
        sleep: Sleeper = asyncio.sleep,
        tick_s: float = TICK_S,
        price_history: PriceHistory | None = None,
        simulate: SimulationFactory | None = None,
    ) -> None:
        self._history = price_history
        self._simulate = simulate
        self._simulations: dict[UUID, Simulating] = {}  # run id -> its simulations
        self._manager = manager
        self._guard = guard
        self._executor = executor
        self._bus = bus
        self._clock = clock
        self._tasks = tasks
        self._sleep = sleep
        self._tick_s = tick_s
        self._sessions: dict[int, SessionConfig] = {}
        self._last_started: dict[int, datetime] = {}
        self._prepared: set[tuple[int, datetime]] = set()
        self._runs: dict[int, _Run] = {}  # session id -> its run in progress
        self._chain_run: dict[UUID, _Run] = {}
        self._wake = asyncio.Event()
        self._subscription: Subscription | None = None
        self._background: list[asyncio.Task[Any]] = []
        self._resumed: list[_Run] = []  # runs carried on after a restart, started by `start`
        self._preparing: dict[int, asyncio.Task[None]] = {}  # session id -> its asset being read

    # --- what the dashboard and the API ask ---

    def sessions(self) -> list[SessionConfig]:
        return list(self._sessions.values())

    @property
    def active_runs(self) -> list[SessionRunRecord]:
        return [run.record for run in self._runs.values()]

    def runs_on(self, broker: Broker) -> bool:
        """Whether a run is going on that broker."""
        return any(run.cfg.session.broker is broker for run in self._runs.values())

    def active_run_of(self, session_id: int) -> SessionRunRecord | None:
        run = self._runs.get(session_id)
        return run.record if run is not None else None

    def simulating(self, session_id: int) -> Simulating | None:
        """The simulations of the session's latest run, while one of them is still going."""
        found = [
            s
            for s in self._simulations.values()
            if s.run.session_id == session_id and not s.finished
        ]
        return found[-1] if found else None

    def market_now(self, session_id: int) -> MarketNow | None:
        """What the market of a running trend session is doing, from memory."""
        run = self._runs.get(session_id)
        if run is None or run.watch is None:
            return None
        return run.watch.state()

    # --- the sessions the engine knows (the API tells it when one is saved, edited or deleted) ---

    def set_session(self, config: SessionConfig) -> None:
        self._sessions[config.id] = config
        self._wake.set()

    def remove_session(self, session_id: int) -> None:
        self._sessions.pop(session_id, None)
        self._last_started.pop(session_id, None)
        self._wake.set()

    # --- life cycle ---

    def start(self, *, schedule: bool = True) -> None:
        """With `schedule=False` no window is started by the clock (a simulation's scheduler runs
        only the window it is given, with `run_window`)."""
        if self._subscription is not None:
            raise RuntimeError("SessionScheduler already started")
        self._subscription = self._bus.subscribe(
            ChainEnded,
            TradeOpened,
            TradeSettled,
            SettingChanged,
            maxsize=100_000,
            policy=OverflowPolicy.DROP_NEWEST,
            name="sessions",
        )
        self._background = [
            self._tasks.spawn(self._consume(self._subscription), name="sessions-events")
        ]
        if schedule:
            self._background.append(self._tasks.spawn(self._loop(), name="sessions-loop"))
        resumed, self._resumed = self._resumed, []
        for run in resumed:
            self._launch(run)

    async def stop(self, *, end_run: bool = True) -> None:
        """No more pairs and no more timers. Runs in progress end as `engine_stopped` (their
        chains are stopped by the manager, which the engine does next); with `end_run=False` (the
        application is closing) they are left going, for the next start to carry on (D-79)."""
        if self._subscription is not None:
            self._bus.unsubscribe(self._subscription)
            self._subscription = None
        runs = list(self._runs.values())
        preparing, self._preparing = self._preparing, {}
        tasks = [
            *self._background,
            *(run.task for run in runs if run.task is not None),
            *preparing.values(),
        ]
        self._background = []
        for run in runs:
            self._close_watch(run)
        simulations, self._simulations = list(self._simulations.values()), {}
        for simulation in simulations:  # a simulation is never carried on after a restart
            if not simulation.finished:
                await simulation.close()
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        for run in runs:
            if run.record.state is RunState.ENDED:
                continue
            if end_run:
                self._end_run(run, RunEndReason.ENGINE_STOPPED)
            else:
                self._update(run, note="the application closed while this run was going")
        self._runs.clear()

    def recover(
        self,
        unfinished: list[SessionRunRecord],
        simulations: Sequence[SimulationRecord] = (),
    ) -> int:
        """Runs still marked as going at start-up belong to the application that stopped. One whose
        window is still open carries on (decision D-79; it starts with `start`); the others end as
        `interrupted`, saying why. Call it after the chain manager's recovery, so the chains it
        carried on are known. Returns how many runs ended."""
        now = self._clock.now()
        ended = 0
        for simulation in simulations:
            self._bus.publish(
                SimulationChanged(
                    occurred_at=now,
                    simulation=replace(
                        simulation,
                        state=RunState.ENDED,
                        end_reason=RunEndReason.INTERRUPTED,
                        ended_at=now,
                        updated_at=now,
                        note="the application stopped; a simulation is not carried on",
                    ),
                )
            )
        for record in unfinished:
            reason = self._resume_refusal(record, now)
            if reason is None:
                self._resumed.append(self._resume(record, now))
                continue
            self._bus.publish(
                SessionRunChanged(
                    occurred_at=now,
                    run=replace(
                        record,
                        state=RunState.ENDED,
                        end_reason=RunEndReason.INTERRUPTED,
                        ended_at=now,
                        updated_at=now,
                        note=f"the application stopped while this run was in progress; {reason}",
                    ),
                )
            )
            ended += 1
        return ended

    def _resume_refusal(self, record: SessionRunRecord, now: datetime) -> str | None:
        """Why a run found going at start-up cannot carry on, or None if it can."""
        config = self._sessions.get(record.session_id)
        if record.session_id in self._runs:
            return "another run of this session is already going"
        if config is None:
            return "its session no longer exists"
        if not config.session.enabled:
            return "its session is switched off"
        if record.state is not RunState.RUNNING:
            return "it was already stopping"
        if now >= record.window_end:
            return "its window ended in the meantime"
        if self._guard.kill_switch:
            return "the kill switch is on"
        if record.account_type is not self._executor.account_type:
            return "the account is not the one it traded on"
        return None

    def _resume(self, record: SessionRunRecord, now: datetime) -> _Run:
        config = self._sessions[record.session_id]
        session = config.session
        run = _Run(
            record=record,
            cfg=config,
            first_at=next_boundary(now, session.duration_s, after=True),
            window_end=record.window_end,
        )
        self._runs[config.id] = run
        for chain in self._manager.active_chains(session.group_id):
            if chain.spec.session_run_id == record.id and chain.spec.pair_no is not None:
                run.chains[chain.id] = chain.spec.pair_no
                run.legs[chain.spec.pair_no] = run.legs.get(chain.spec.pair_no, 0) + 1
                self._chain_run[chain.id] = run
        missed = (
            _candles_between(record.updated_at, now, run.window_end, session.duration_s)
            if session.mode is SessionMode.EVERY_CANDLE and session.opens is OpenRule.WINDOW
            else 0  # a trend session cannot say which candles it would have traded
        )
        self._update(
            run,
            rounds_skipped=record.rounds_skipped + missed,
            note=f"carried on after a restart: {missed} round(s) missed while the application "
            "was not running",
        )
        log.info(
            "session_run_resumed",
            session=session.name,
            rounds_missed=missed,
            chains=len(run.chains),
        )
        return run

    # --- the owner's controls ---

    def start_now(self, session_id: int) -> SessionRunRecord:
        """Begin a run at once, for a window of the session's usual length; the first pair goes
        out immediately (not at a candle boundary)."""
        config = self._sessions.get(session_id)
        if config is None:
            raise SessionNotLoadedError("The engine does not know this session yet; try again.")
        if session_id in self._runs:
            raise SessionRunActiveError("This session is already running. Stop it first.")
        broker = config.session.broker
        if self._executor.is_off(broker):
            raise BrokerOffError(
                f"{broker.label} is switched off: switch it on in Settings to run this session."
            )
        now = self._clock.now()
        length = window_length(config.session.start_time, config.session.end_time)
        return self._begin_run(config, "manual", first_at=now, window_end=now + length).record

    def run_window(
        self, config: SessionConfig, *, first_at: datetime, window_end: datetime
    ) -> SessionRunRecord:
        """Run one given window of `config` (a simulation's scheduler)."""
        self.set_session(config)
        return self._begin_run(
            config, "simulation", first_at=first_at, window_end=window_end
        ).record

    def stop_run(
        self, session_id: int, reason: RunEndReason = RunEndReason.STOPPED
    ) -> SessionRunRecord:
        """No new pairs from now on; the chains already running finish (decision D-72). Also
        stops the session's simulations, which may still be going after the run has ended."""
        lingering = self.simulating(session_id)
        for simulation in self._simulations.values():
            if simulation.run.session_id == session_id:
                simulation.stop(reason)
        run = self._runs.get(session_id)
        if run is None:
            if lingering is None:
                raise NoActiveRunError("This session has no run in progress.")
            return lingering.run
        self._begin_stop(run, reason)
        return run.record

    # --- the loop that waits for windows ---

    async def _loop(self) -> None:
        while True:
            try:
                await self._tick()
            except asyncio.CancelledError:
                raise
            except Exception:
                log.exception("session_scheduler_error")
                await self._sleep(5.0)

    async def _tick(self) -> None:
        """Start the windows that are due, read the assets of those about to be, and wait for
        whichever comes next. Nothing here waits for a broker: with several sessions, one slow
        answer must not make another miss its start."""
        now = self._clock.now()
        self._prepared = {k for k in self._prepared if k[1] > now - timedelta(days=1)}
        wake_at: datetime | None = None
        started = False
        for config, window in self._planned(now):
            if now >= window.start:
                self._window_opens(config, window)
                started = True
                continue
            moment = window.start - timedelta(seconds=PREPARE_S)
            if now >= moment:
                key = (config.id, window.start)
                if key not in self._prepared:
                    self._prepared.add(key)
                    self._prepare_in_background(config)
                moment = window.start
            wake_at = moment if wake_at is None else min(wake_at, moment)
        if not started:  # after a start, look again at once: there is a new next window
            await self._pause(wake_at)

    def _window_opens(self, config: SessionConfig, window: Window) -> None:
        self._last_started[config.id] = window.start
        if config.id in self._runs:
            log.warning(
                "session_window_skipped",
                session=config.session.name,
                reason="this session is already running",
            )
            return
        self._begin_run(config, "schedule", first_at=window.start, window_end=window.end)

    def _planned(self, now: datetime) -> list[tuple[SessionConfig, Window]]:
        """The next window of every enabled session, earliest first. Windows that began more than
        a moment ago are not offered: a window open when the engine starts is never started by
        itself (decision D-73)."""
        since = now - timedelta(seconds=START_GRACE_S)
        found: list[tuple[SessionConfig, Window]] = []
        for config in self._sessions.values():
            session = config.session
            if not session.enabled:
                continue
            last = self._last_started.get(config.id)
            for window in windows_between(session, since, since + timedelta(days=SEARCH_DAYS)):
                if last is not None and window.start <= last:
                    continue
                found.append((config, window))
                break
        return sorted(found, key=lambda planned: planned[1].start)

    async def _prepare(self, config: SessionConfig) -> None:
        """Do the one-time per-asset work ahead of the first order, so that order does not pay
        for it. Best effort: a failure here shows up as a skipped round, with its reason."""
        session = config.session
        adapter = self._executor.adapter(session.broker)
        if adapter is None:
            return  # the round says why when it is due
        try:
            await asyncio.wait_for(
                adapter.prepare_asset(session.asset, session.duration_s), PREPARE_TIMEOUT_S
            )
        except Exception as exc:
            log.warning("session_prepare_failed", asset=session.asset, error=str(exc)[:200])

    def _prepare_in_background(self, config: SessionConfig) -> None:
        """Ask the broker for a session's asset and payout, without holding anything up."""
        task = self._preparing.get(config.id)
        if task is not None and not task.done():
            return
        self._preparing[config.id] = self._tasks.spawn(
            self._prepare(config), name="session-prepare"
        )

    async def _pause(self, until: datetime | None) -> None:
        """Wait until `until` (at most one tick), or until a session is saved or removed."""
        self._wake.clear()
        timeout = self._tick_s
        if until is not None:
            timeout = min(timeout, (until - self._clock.now()).total_seconds())
        if timeout <= 0:
            await asyncio.sleep(0)
            return
        await _race(self._sleep(timeout), self._wake.wait())

    # --- a run ---

    def _begin_run(
        self, config: SessionConfig, started_by: str, *, first_at: datetime, window_end: datetime
    ) -> _Run:
        now = self._clock.now()
        record = SessionRunRecord(
            id=new_id(),
            session_id=config.id,
            started_by=started_by,
            account_type=self._executor.account_type,
            started_at=now,
            window_end=window_end,
            state=RunState.RUNNING,
            updated_at=now,
        )
        run = _Run(record=record, cfg=config, first_at=first_at, window_end=window_end)
        self._runs[config.id] = run
        self._bus.publish(SessionRunChanged(occurred_at=now, run=record))
        log.info(
            "session_run_started",
            session=config.session.name,
            started_by=started_by,
            window_end=window_end.isoformat(),
        )
        self._launch(run)
        self._start_simulation(run)
        return run

    def _start_simulation(self, run: _Run) -> None:
        """Set up beside a new run, once, with no I/O (a few milliseconds before its first order):
        it must be there to hear the first pair. A failure here costs only the simulations."""
        self._simulations = {k: s for k, s in self._simulations.items() if not s.finished}
        for older in self._simulations.values():
            if older.run.session_id == run.cfg.id:
                older.stop(RunEndReason.STOPPED)  # the new run is the one to watch
        if self._simulate is None or not run.cfg.session.simulations:
            return
        try:
            run.simulation = self._simulate(run.cfg, run.record, run.first_at)
        except Exception:
            log.exception("session_simulation_failed", session=run.cfg.session.name)
            return
        self._simulations[run.record.id] = run.simulation

    def _launch(self, run: _Run) -> None:
        run.task = self._tasks.spawn(self._drive(run), name=f"session-run-{run.record.id}")

    async def _drive(self, run: _Run) -> None:
        try:
            await self._rounds(run)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            log.exception("session_run_crashed", session=run.cfg.session.name)
            self._update(run, note=f"internal error: {type(exc).__name__}: {exc}"[:500])
            self._begin_stop(run, RunEndReason.ERROR)
        while run.chains:
            await self._wait(run, None)
        await self._drain_events()
        self._end_run(run, run.stop_reason or RunEndReason.ERROR)

    async def _rounds(self, run: _Run) -> None:
        session = run.cfg.session
        # The payout is read before the first round (a scheduled run did it a minute ahead; for
        # Start now and a run carried on after a restart this is the first time).
        await self._prepare(run.cfg)
        if session.opens is OpenRule.BREAKOUT:
            self._start_watch(run)  # reading the recent prices takes a moment: begin now
        if run.chains and session.mode is not SessionMode.EVERY_CANDLE:
            # one pair at a time: a pair carried on after a restart finishes first
            await self._wait_pair_over(run)
            if run.stopping:
                return
            ready = self._clock.now() + timedelta(seconds=session.pause_s)
            run.first_at = max(
                run.first_at,
                next_boundary(ready - timedelta(seconds=ALIGN_GRACE_S), session.duration_s),
            )
        await self._wait_until(run, run.first_at)
        while not run.stopping:
            if (reason := self._reason_to_stop(run)) is not None:
                self._begin_stop(run, reason)
                break
            if session.opens is OpenRule.BREAKOUT:
                trending = await self._trend_is_on(run)
                if run.stopping or self._reason_to_stop(run) is not None:
                    continue  # something happened while the prices were waited for
                if not trending:
                    next_at = next_boundary(self._clock.now(), session.duration_s, after=True)
                    if next_at >= run.window_end:
                        self._begin_stop(run, RunEndReason.WINDOW_ENDED)
                        break
                    await self._wait_until(run, next_at)
                    continue
            every_candle = session.mode is SessionMode.EVERY_CANDLE
            open_pairs = self._open_pairs(run)
            problem: str | None = None
            opened = False
            if every_candle and open_pairs >= session.max_open_pairs:
                # the limit: this candle gets no pair, and the run says so
                self._skip_round(
                    run,
                    f"{open_pairs} pair(s) are already open: the limit is {session.max_open_pairs}",
                )
            else:
                problem = self._pair_problem(run.cfg)
                opened = problem is None and self._open_pair(run)
                if problem is not None:
                    self._skip_round(run, problem)
            if run.stopping:
                break
            if opened and not every_candle:
                await self._wait_pair_over(run)
                if run.stopping:
                    break
                ready = self._clock.now() + timedelta(seconds=session.pause_s)
                next_at = next_boundary(
                    ready - timedelta(seconds=ALIGN_GRACE_S), session.duration_s
                )
            else:
                # every candle: whatever is still running keeps running; the next pair is for the
                # next candle. A skipped round (either mode) is tried again at the next candle.
                next_at = next_boundary(self._clock.now(), session.duration_s, after=True)
            if next_at >= run.window_end:
                self._begin_stop(run, RunEndReason.WINDOW_ENDED)
                break
            await self._wait_until(run, next_at)

    # --- trading only while a trend is on (decision D-90) ---

    def _start_watch(self, run: _Run) -> None:
        session = run.cfg.session
        adapter = self._executor.adapter(session.broker)
        if run.watch is not None or self._history is None or not isinstance(adapter, PriceStream):
            return
        run.watch = TrendWatch(
            session,
            stream=adapter,
            history=self._history,
            connected_since=lambda: adapter.connected_since,
            clock=self._clock,
            tasks=self._tasks,
        )

    async def _trend_is_on(self, run: _Run) -> bool:
        """Whether a pair may open now. Waits a moment for the price that ends the last candle."""
        self._start_watch(run)
        watch = run.watch
        if watch is None:
            broker = run.cfg.session.broker.label
            self._say(run, f"{broker} cannot give live prices, so no trend can be seen")
            return False
        watch.refresh()
        length = run.cfg.session.duration_s
        now = self._clock.now()
        boundary = int(now.timestamp() // length) * length
        # Long candles take long to read (a day of prices for 15-minute ones): a pair a tenth of a
        # candle late is better than no pair until the next one.
        patience = max(PREPARE_TIMEOUT_S, length / 10) if watch.loading else ALIGN_GRACE_S
        deadline = now + timedelta(seconds=patience)
        while not run.stopping:
            run.changed.clear()
            watch.changed.clear()
            left = (deadline - self._clock.now()).total_seconds()
            if watch.knows(boundary) or left <= 0 or (watch.problem and not watch.loading):
                break
            await _race(self._sleep(left), watch.changed.wait(), run.changed.wait())
        market = watch.state()
        self._say(run, market.text)
        return market.may_open

    def _say(self, run: _Run, text: str) -> None:
        """Put what the market is doing in the run's note, when it changes."""
        if text != run.said:
            run.said = text
            log.info("session_market", session=run.cfg.session.name, market=text)
            self._update(run, note=text[:500])

    def _close_watch(self, run: _Run) -> None:
        if run.watch is not None:
            run.watch.close()
            run.watch = None

    def _open_pairs(self, run: _Run) -> int:
        """Pairs with at least one chain still running."""
        self._reconcile(run)
        return len(set(run.chains.values()))

    def _reason_to_stop(self, run: _Run) -> RunEndReason | None:
        session, record = run.cfg.session, run.record
        if self._clock.now() >= run.window_end:
            return RunEndReason.WINDOW_ENDED
        if self._guard.kill_switch:
            return RunEndReason.KILL_SWITCH
        if session.profit_target is not None and record.profit >= session.profit_target:
            return RunEndReason.PROFIT_TARGET
        if session.loss_limit is not None and record.profit <= -session.loss_limit:
            return RunEndReason.LOSS_LIMIT
        if session.max_pairs is not None and record.pairs_opened >= session.max_pairs:
            return RunEndReason.MAX_PAIRS
        return None

    def _pair_problem(self, config: SessionConfig) -> str | None:
        """Why a pair cannot be opened right now (both orders are checked before either is sent),
        or None. Everything is read from memory."""
        session, settings = config.session, config.settings
        if (blocked := self._guard.signal_block_reason(session.group_id)) is not None:
            return blocked
        broker = session.broker
        adapter = self._executor.adapter(broker)
        if adapter is None:
            return f"{broker.label} is not set up: its login is missing"
        if self._executor.is_off(broker):
            return f"{broker.label} is switched off"
        if adapter.state is not ConnectionState.CONNECTED:
            return f"{broker.label} is not connected"
        if (refused := adapter.order_refusal(session.asset, session.duration_s)) is not None:
            return refused
        if not adapter.is_open(session.asset):
            return f"{session.asset} is closed (or unknown to {broker.label})"
        try:
            payout = adapter.payout(session.asset, session.duration_s // 60)
        except BrokerError as exc:
            return f"the payout of {session.asset} cannot be read: {exc}"
        if payout is None:
            self._prepare_in_background(config)  # so that a later round can trade
            return f"the payout of {session.asset} is not known"
        if payout < settings.min_payout_pct:
            return (
                f"the payout of {session.asset} is {payout}%, below the minimum "
                f"{settings.min_payout_pct}%"
            )
        return None

    def _open_pair(self, run: _Run) -> bool:
        """Hand both legs to the manager, one straight after the other (no waiting in between).
        False if the first was not started: then nothing was sent."""
        session = run.cfg.session
        number = run.record.pairs_opened + 1
        for direction in (Direction.CALL, Direction.PUT):
            chain_id = self._open_leg(run, number, direction)
            if chain_id is None:
                if number not in run.legs:
                    self._skip_round(run, "the first order of the pair was refused: see the inbox")
                    return False
                break
            run.chains[chain_id] = number
            run.legs[number] = run.legs.get(number, 0) + 1
            self._chain_run[chain_id] = run
            if run.simulation is not None:
                run.simulation.leg(chain_id, direction, self._clock.now())
        self._update(run, pairs_opened=number)
        self._refresh_lopsided(run, number)
        if session.max_pairs is not None and number >= session.max_pairs:
            self._begin_stop(run, RunEndReason.MAX_PAIRS)
        return True

    def _open_leg(self, run: _Run, number: int, direction: Direction) -> UUID | None:
        session = run.cfg.session
        now = self._clock.now()
        stamp = self._clock.monotonic_ns()
        text = (
            f"{session.name}: pair {number}, {direction.value.upper()} {session.asset} "
            f"{session.duration_s // 60}m"
        )
        signal = Signal(
            id=new_id(),
            group_id=session.group_id,
            asset=session.asset,
            direction=direction,
            duration_s=session.duration_s,
            received_at=now,
            entry_at=None,
            t_msg_received_ns=stamp,
            t_parsed_ns=stamp,
            raw_text=text,
        )
        # The chain row points at this inbox row, so it is published first
        self._bus.publish(
            SignalReceived(
                occurred_at=now,
                signal=SignalRecord(
                    id=signal.id,
                    group_id=signal.group_id,
                    telegram_message_id=None,
                    received_at=now,
                    raw_text=text,
                    status=SignalStatus.PARSED,
                    asset=signal.asset,
                    direction=direction,
                    duration_s=signal.duration_s,
                ),
            )
        )
        return self._manager.open_session_chain(signal, run_id=run.record.id, pair_no=number)

    def _skip_round(self, run: _Run, reason: str) -> None:
        log.info("session_round_skipped", session=run.cfg.session.name, reason=reason)
        self._update(run, rounds_skipped=run.record.rounds_skipped + 1, note=reason[:500])

    async def _wait_pair_over(self, run: _Run) -> None:
        """Sequential mode: nothing else opens until both chains of the pair have ended."""
        while run.chains and not run.stopping:
            if self._clock.now() >= run.window_end:
                self._begin_stop(run, RunEndReason.WINDOW_ENDED)
                return
            await self._wait(run, run.window_end)

    async def _wait_until(self, run: _Run, target: datetime) -> None:
        while not run.stopping and self._clock.now() < target:
            await self._wait(run, target)

    async def _wait(self, run: _Run, until: datetime | None) -> None:
        """Wait at most a tick (or until `until`), or until something happens to the run."""
        run.changed.clear()
        self._reconcile(run)
        timeout = self._tick_s
        if until is not None:
            timeout = min(timeout, (until - self._clock.now()).total_seconds())
        if timeout <= 0:
            await asyncio.sleep(0)
            return
        await _race(self._sleep(timeout), run.changed.wait())

    def _reconcile(self, run: _Run) -> None:
        """A safety net: forget chains the manager no longer runs, in case an event was lost."""
        running = {c.id for c in self._manager.active_chains(run.cfg.session.group_id)}
        for chain_id in [c for c in run.chains if c not in running]:
            run.chains.pop(chain_id, None)

    async def _drain_events(self) -> None:
        """Give the event consumer the turns it needs to book every trade of the run."""
        subscription = self._subscription
        for _ in range(DRAIN_ATTEMPTS):
            if subscription is None or not subscription.depth:
                return
            await asyncio.sleep(0)

    # --- stopping and ending ---

    def _begin_stop(self, run: _Run, reason: RunEndReason) -> None:
        """No more pairs. The first reason is the one recorded."""
        if run.stopping or run.record.state is RunState.ENDED:
            return
        run.stop_reason = reason
        log.info("session_run_stopping", session=run.cfg.session.name, reason=reason.value)
        self._update(run, state=RunState.STOPPING)
        run.changed.set()

    def _end_run(self, run: _Run, reason: RunEndReason) -> None:
        now = self._clock.now()
        self._close_watch(run)
        self._update(run, state=RunState.ENDED, end_reason=reason, ended_at=now)
        for chain_id in [c for c, r in self._chain_run.items() if r is run]:
            del self._chain_run[chain_id]
        if self._runs.get(run.cfg.id) is run:
            del self._runs[run.cfg.id]
        if run.simulation is not None:
            run.simulation.real_run_ended(run.record)
        self._wake.set()
        log.info(
            "session_run_ended",
            session=run.cfg.session.name,
            reason=reason.value,
            pairs=run.record.pairs_opened,
            profit=str(run.record.profit),
        )

    def _update(self, run: _Run, **changes: Any) -> None:
        run.record = replace(run.record, updated_at=self._clock.now(), **changes)
        self._bus.publish(SessionRunChanged(occurred_at=run.record.updated_at, run=run.record))

    # --- what happened to the chains ---

    async def _consume(self, subscription: Subscription) -> None:
        while True:
            try:
                event = await subscription.get()
            except SubscriptionClosedError:
                return
            try:
                self._handle(event)
            except Exception:
                log.exception("session_event_failed", event_name=event.name)

    def _handle(self, event: Event) -> None:
        match event:
            case TradeOpened(trade=trade):
                run = self._chain_run.get(trade.chain_id)
                if run is not None and run.simulation is not None:
                    run.simulation.real_opened(trade)
            case TradeSettled(trade=trade):
                run = self._chain_run.get(trade.chain_id)
                if run is None or trade.profit is None or trade.status not in RESULT_TRADE_STATUSES:
                    return
                if run.simulation is not None:
                    run.simulation.real_settled(trade)
                self._update(run, profit=run.record.profit + trade.profit)
                if (reason := self._reason_to_stop(run)) is not None:
                    self._begin_stop(run, reason)
            case ChainEnded(chain=chain):
                run = self._chain_run.pop(chain.id, None)
                if run is None:
                    return
                run.chains.pop(chain.id, None)
                if chain.status is ChainStatus.FAILED and chain.step == 0 and chain.pair_no:
                    self._note_refused_leg(run, chain.pair_no)
                run.changed.set()
            case SettingChanged(setting=setting):
                if setting.key == KEY_KILL_SWITCH and setting.value is True:
                    for run in list(self._runs.values()):
                        self._begin_stop(run, RunEndReason.KILL_SWITCH)
                    for simulation in list(self._simulations.values()):
                        simulation.stop(RunEndReason.KILL_SWITCH)

    def _note_refused_leg(self, run: _Run, number: int) -> None:
        run.refused_legs[number] = run.refused_legs.get(number, 0) + 1
        self._refresh_lopsided(run, number)

    def _refresh_lopsided(self, run: _Run, number: int) -> None:
        """A pair is lopsided when exactly one of its legs is exposed: the second order was
        refused outright, or a limit refused one of the two at its first order. (Both refused is
        not: nothing was exposed.)"""
        lopsided = sum(
            1 for n, opened in run.legs.items() if opened - run.refused_legs.get(n, 0) == 1
        )
        if lopsided != run.record.lopsided_pairs:
            self._update(
                run,
                lopsided_pairs=lopsided,
                note=f"pair {number}: only one leg is running (the other order was refused)",
            )


def _candles_between(since: datetime, now: datetime, end: datetime, length_s: int) -> int:
    """How many candles began after `since`, up to `now` and before `end`."""
    count = 0
    boundary = next_boundary(since, length_s, after=True)
    while boundary <= now and boundary < end:
        count += 1
        boundary += timedelta(seconds=length_s)
    return count


async def _race(*waits: Awaitable[Any]) -> None:
    """Return when the first of the awaitables finishes; the others are cancelled."""
    futures = [asyncio.ensure_future(w) for w in waits]
    try:
        await asyncio.wait(futures, return_when=asyncio.FIRST_COMPLETED)
    finally:
        for future in futures:
            if not future.done():
                future.cancel()
        await asyncio.gather(*futures, return_exceptions=True)
