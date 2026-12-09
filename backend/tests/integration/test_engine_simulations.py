"""Simulations beside a real session (Phase 43 on Deriv, Phase 44 on Quotex; decisions D-92, D-93):
other ways of trading the same live market, decided by the prices, with no order sent. Fake brokers,
scripted prices, timers moved by the test. Here the price rises every second, so a CALL wins and a
PUT loses."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

import pytest

from app.domain.enums import (
    Broker,
    Direction,
    OpenRule,
    RunEndReason,
    RunState,
    SessionMode,
    Strategy,
)
from app.domain.records import (
    SimulationRecord,
    SimulationSpec,
    SimulationTradeRecord,
)
from app.engine.errors import NoActiveRunError
from app.events.types import SimulationChanged, SimulationTraded
from app.quotex.base import TradeOutcome
from tests.factories import make_session
from tests.integration.test_engine_trend_sessions import ScriptedHistory, play, trend_rig
from tests.session_support import SessionRig, make_session_rig

D = Decimal
ASSET = "R_75"


def at(hour: int, minute: int = 0, second: int = 0) -> datetime:
    return datetime(2026, 11, 1, hour, minute, second, tzinfo=UTC)


def spec(strategy: Strategy, opens: OpenRule = OpenRule.WINDOW) -> SimulationSpec:
    return SimulationSpec(strategy, D("1.00"), 2, (D("2.0"), D("3.0")), opens)


BOTH = (spec(Strategy.MARTINGALE), spec(Strategy.FLIP_EVERY_LOSS))


def rig(**overrides: Any) -> SessionRig:
    """A Deriv session 11:00-11:10 of 1-minute trades, one pair, with two simulations."""
    values: dict[str, Any] = {
        "broker": Broker.DERIV,
        "asset": ASSET,
        "duration_s": 60,
        "end_time": at(11, 10).time(),
        "max_pairs": 1,
        "simulations": BOTH,
        "strategy": Strategy.MARTINGALE,
        "hold_results": False,
        **overrides,
    }
    return make_session_rig(with_deriv=True, **values)


def rising(epoch: int) -> float:
    return float(epoch - at(10).timestamp())


async def feed(
    s: SessionRig,
    upto: datetime,
    *,
    after: datetime | None = None,
    price: Callable[[int], float] = rising,
) -> None:
    """Time goes by, a price arriving every second."""
    assert s.rig.deriv is not None
    first = after or at(10, 59, 55)
    for epoch in range(int(first.timestamp()), int(upto.timestamp()) + 1):
        await s.timers.advance_to(datetime.fromtimestamp(epoch, UTC))
        s.rig.deriv.push_price(ASSET, epoch, price(epoch))
        await s.timers.settle(10)
    await s.timers.settle()


def simulations(s: SessionRig) -> list[SimulationRecord]:
    """The latest record of each simulation, in the session's order."""
    latest = {
        e.simulation.id: e.simulation for e in s.rig.collect() if isinstance(e, SimulationChanged)
    }
    return sorted(latest.values(), key=lambda r: (r.started_at, r.number))


def sim_trades(s: SessionRig, number: int) -> list[SimulationTradeRecord]:
    owner = next(r.id for r in simulations(s) if r.number == number)
    return [
        e.trade
        for e in s.rig.collect()
        if isinstance(e, SimulationTraded) and e.trade.simulation_id == owner
    ]


def deriv_orders(s: SessionRig) -> int:
    assert s.rig.deriv is not None
    return len(s.rig.deriv.orders)


async def test_other_strategies_are_decided_by_the_prices_and_send_no_order() -> None:
    s = rig()
    await s.start()
    await feed(s, at(11, 4))

    martingale, flip = simulations(s)
    # CALL wins at once (+0.88). The PUT leg: martingale stays PUT and loses 1 + 2 + 3; flip turns
    # to CALL at its second trade (stake 2) and wins 1.76.
    assert (martingale.profit, martingale.chains_won, martingale.chains_lost) == (D("-5.12"), 1, 1)
    assert (flip.profit, flip.chains_won, flip.chains_lost) == (D("1.64"), 2, 0)
    assert (martingale.trades, martingale.trades_won) == (4, 1)
    assert (flip.trades, flip.trades_won) == (3, 2)
    for record in (martingale, flip):
        assert (record.state, record.end_reason) == (RunState.ENDED, RunEndReason.MAX_PAIRS)
        assert record.pairs_opened == 1 and record.chains_cut == 0
    # Nothing of this was sent or counted: only the real pair's two orders (both won).
    assert deriv_orders(s) == 2
    run = s.run()
    assert (run.profit, run.pairs_opened, run.state) == (D("1.76"), 1, RunState.ENDED)
    assert len(s.chains()) == 2
    puts = [t for t in sim_trades(s, 1) if t.origin is Direction.PUT]
    assert [(t.step, t.direction, t.stake) for t in puts] == [
        (0, Direction.PUT, D("1.00")),
        (1, Direction.PUT, D("2.00")),
        (2, Direction.PUT, D("3.00")),
    ]
    assert all(t.exit > t.entry for t in puts)
    await s.stop()


async def test_the_first_trade_starts_when_the_real_one_did() -> None:
    s = rig()
    await s.start()
    await feed(s, at(11, 4))
    first = [t for t in sim_trades(s, 1) if t.step == 0]
    assert [(t.started_at, t.real_timing) for t in first] == [(at(11), True)] * 2
    later = [t for t in sim_trades(s, 1) if t.step == 1]
    # the real pair won at once, so there is no real second trade: the usual gap after the end
    assert [(t.started_at, t.real_timing) for t in later] == [(at(11, 1, 2), False)]
    await s.stop()


@pytest.mark.parametrize("first", [TradeOutcome.WON, TradeOutcome.LOST])
async def test_the_rule_is_checked_against_the_real_trades(first: TradeOutcome) -> None:
    s = rig()
    assert s.rig.deriv is not None
    # on a rising price the first order (the CALL) must win: when the "broker" says it lost,
    # the rule disagrees with it
    s.rig.deriv.script_results(first, TradeOutcome.LOST, TradeOutcome.LOST, TradeOutcome.LOST)
    await s.start()
    await feed(s, at(11, 4))
    orders = s.rig.deriv.orders
    right = sum((o.direction is Direction.CALL) == (o.outcome is TradeOutcome.WON) for o in orders)
    assert 0 < right <= len(orders)
    if first is TradeOutcome.LOST:
        assert right < len(orders)
    for record in simulations(s):
        assert (record.checked, record.agreed) == (len(orders), right)
    await s.stop()


async def test_a_simulation_stops_at_its_own_loss_limit_while_others_go_on() -> None:
    s = rig(max_pairs=None, loss_limit=D("4.00"), end_time=at(11, 8).time())
    await s.start()
    await feed(s, at(11, 8, 30))
    martingale, flip = simulations(s)
    assert (martingale.end_reason, martingale.pairs_opened) == (RunEndReason.LOSS_LIMIT, 1)
    assert flip.end_reason is RunEndReason.WINDOW_ENDED and flip.pairs_opened > 1
    assert flip.profit == D("1.64") * flip.pairs_opened
    await s.stop()


async def test_the_simulations_go_on_after_the_real_run_has_ended() -> None:
    s = rig()
    await s.start()
    await feed(s, at(11, 0, 30))
    assert s.run().state is RunState.ENDED  # one pair, won at once
    still = s.scheduler.simulating(1)
    assert still is not None and still.run.state is RunState.ENDED
    assert [r.state for r in still.records()] == [RunState.STOPPING] * 2  # their one pair is open
    await feed(s, at(11, 4), after=at(11, 0, 31))
    assert s.scheduler.simulating(1) is None
    assert s.rig.deriv is not None
    assert s.rig.deriv.watched == []  # the price stream was let go
    await s.stop()


async def test_stop_stops_the_simulations_too_also_when_only_they_are_going() -> None:
    s = rig(max_pairs=None, mode=SessionMode.EVERY_CANDLE, max_open_pairs=20)
    await s.start()
    await feed(s, at(11, 1, 30))
    run = s.scheduler.stop_run(1)
    assert run.session_id == 1
    await feed(s, at(11, 6), after=at(11, 1, 31))
    for record in simulations(s):
        assert (record.state, record.end_reason) == (RunState.ENDED, RunEndReason.STOPPED)
        assert record.pairs_opened == 2  # the ones open finished; no new one
    with pytest.raises(NoActiveRunError):
        s.scheduler.stop_run(1)
    await s.stop()


async def test_a_new_run_stops_the_older_simulations_also_when_it_has_none() -> None:
    s = rig(max_pairs=None, profit_target=D("1.00"))
    await s.start()
    await feed(s, at(11, 0, 30))
    assert s.run().state is RunState.ENDED  # the real run reached its target
    assert [r.state for r in simulations(s)] == [RunState.RUNNING] * 2
    s.engine.set_session(replace(s.session, simulations=()), s.settings)
    s.scheduler.start_now(1)
    assert RunState.RUNNING not in [r.state for r in simulations(s)]
    await s.stop()


async def test_stop_after_the_real_run_ended_stops_what_is_left() -> None:
    s = rig()
    await s.start()
    await feed(s, at(11, 0, 30))
    run = s.scheduler.stop_run(1)
    assert run.state is RunState.ENDED  # the real run's record
    await feed(s, at(11, 4), after=at(11, 0, 31))
    assert s.scheduler.simulating(1) is None
    await s.stop()


async def test_the_kill_switch_stops_the_simulations() -> None:
    s = rig(max_pairs=None, mode=SessionMode.EVERY_CANDLE, max_open_pairs=20)
    await s.start()
    await feed(s, at(11, 0, 30))
    s.engine.manager.engage_kill_switch()
    await feed(s, at(11, 5), after=at(11, 0, 31))
    for record in simulations(s):
        assert record.end_reason is RunEndReason.KILL_SWITCH
        assert record.pairs_opened == 1
    await s.stop()


async def test_stopping_the_engine_ends_the_simulations() -> None:
    s = rig()
    await s.start()
    await feed(s, at(11, 0, 30))
    await s.stop()
    for record in simulations(s):
        assert (record.state, record.end_reason) == (RunState.ENDED, RunEndReason.ENGINE_STOPPED)


async def test_a_simulation_found_going_at_start_up_is_closed_as_interrupted() -> None:
    first = rig()
    await first.start()
    await feed(first, at(11, 0, 30))
    unfinished = simulations(first)[0]
    await first.stop()

    s = rig()
    s.scheduler.recover([], [unfinished])
    [record] = simulations(s)
    assert (record.id, record.state) == (unfinished.id, RunState.ENDED)
    assert record.end_reason is RunEndReason.INTERRUPTED
    await s.stop()


async def test_without_a_price_a_trade_is_not_guessed() -> None:
    s = rig()
    await s.start()
    await s.timers.advance_to(at(11, 4))  # no price ever arrives, and there is no history
    for record in simulations(s):
        assert (record.chains_cut, record.trades, record.profit) == (2, 0, D(0))
        assert record.state is RunState.ENDED
    await s.stop()


class RisingHistory(ScriptedHistory):
    """Deriv's public prices: the same rising line."""

    async def page(self, asset: str, *, start: int, end: int, count: int) -> Any:
        from app.brokers.history import TickPage

        times = list(range(start, end + 1))[-count:]
        return TickPage(times, [rising(t) for t in times])


async def test_prices_the_stream_missed_are_read_from_the_history() -> None:
    s = rig(price_history=RisingHistory())
    await s.start()
    await s.timers.advance_to(at(11, 5))
    martingale, flip = simulations(s)
    assert (martingale.profit, flip.profit) == (D("-5.12"), D("1.64"))
    assert martingale.chains_cut == flip.chains_cut == 0
    await s.stop()


async def test_a_breakout_simulation_beside_a_session_that_trades_all_through() -> None:
    s, _ = trend_rig(
        opens=OpenRule.WINDOW,
        simulations=(spec(Strategy.FLIP_EVERY_LOSS, OpenRule.BREAKOUT),),
    )
    await s.start()
    await play(s, at(11, 8, 59))
    [breakout] = simulations(s)
    assert s.run().pairs_opened == 9  # every candle from 11:00
    assert breakout.pairs_opened == 7  # from the breakout at 11:02, as a trend session would
    assert "trending up" in (breakout.note or "")
    await s.stop()


async def test_a_session_without_simulations_follows_no_prices() -> None:
    s = rig(simulations=())
    await s.start()
    await feed(s, at(11, 1))
    assert simulations(s) == [] and s.scheduler.simulating(1) is None
    assert s.rig.deriv is not None and s.rig.deriv.watched == []
    await s.stop()


def test_a_simulation_needs_one_multiplier_per_step() -> None:
    with pytest.raises(ValueError, match="one multiplier per step"):
        SimulationSpec(Strategy.MARTINGALE, D("1.00"), 2, (D("2.0"),))
    assert make_session().simulations == ()


async def test_a_simulation_that_cannot_start_does_not_cost_the_real_run() -> None:
    s = rig()

    def broken(*args: object) -> Any:
        raise RuntimeError("boom")

    s.scheduler._simulate = broken
    await s.start()
    await feed(s, at(11, 0, 30))
    assert deriv_orders(s) == 2 and s.run().profit == D("1.76")
    await s.stop()


async def test_a_gap_in_the_stream_is_not_used_to_decide_a_trade() -> None:
    # the connection drops in the middle of the first trade: its prices are not complete, there is
    # no history to fill them from, so nothing is decided on them
    s = rig()
    await s.start()
    assert s.rig.deriv is not None
    await feed(s, at(11, 0, 20))
    s.rig.deriv.simulate_connection_loss()
    await s.timers.advance_to(at(11, 0, 45))
    s.rig.deriv.simulate_connection_restored()
    await feed(s, at(11, 4), after=at(11, 0, 46))
    for record in simulations(s):
        assert (record.chains_cut, record.trades, record.profit) == (2, 0, D(0))
    await s.stop()


# --- the same on Quotex (Phase 44, decision D-93) ---

QUOTEX_ASSET = "EURUSD_otc"


def quotex_rig(**overrides: Any) -> SessionRig:
    """A Quotex session 11:00-11:10 of 1-minute trades, one pair, with two simulations."""
    values: dict[str, Any] = {
        "broker": Broker.QUOTEX,
        "asset": QUOTEX_ASSET,
        "duration_s": 60,
        "end_time": at(11, 10).time(),
        "max_pairs": 1,
        "simulations": BOTH,
        "strategy": Strategy.MARTINGALE,
        "hold_results": False,
        **overrides,
    }
    s = make_session_rig(**values)
    s.adapter.add_asset(QUOTEX_ASSET, payout=88)
    place = s.adapter.place_order

    async def slow(*args: Any, **kwargs: Any) -> Any:
        """Quotex acknowledges an order a moment after the decision (1.8 s at the median)."""
        s.rig.clock.advance(1.8)
        return await place(*args, **kwargs)

    s.adapter.place_order = slow
    return s


async def quotex_feed(
    s: SessionRig,
    upto: datetime,
    *,
    after: datetime | None = None,
    price: Callable[[int], float] = rising,
) -> None:
    first = after or at(10, 59, 55)
    for epoch in range(int(first.timestamp()), int(upto.timestamp()) + 1):
        await s.timers.advance_to(datetime.fromtimestamp(epoch, UTC))
        s.adapter.push_price(QUOTEX_ASSET, epoch, price(epoch))
        await s.timers.settle(10)
    await s.timers.settle()


async def test_quotex_simulations_are_decided_by_the_prices_and_send_no_order() -> None:
    s = quotex_rig()
    await s.start()
    await quotex_feed(s, at(11, 4))

    martingale, flip = simulations(s)
    for record in (martingale, flip):
        assert (record.state, record.end_reason) == (RunState.ENDED, RunEndReason.MAX_PAIRS)
        assert record.pairs_opened == 1 and record.chains_cut == 0
    # a rising price: the CALL wins at once, the PUT loses until the flip turns it (as on Deriv)
    assert martingale.chains_won == 1 and martingale.chains_lost == 1
    assert flip.chains_won == 2 and flip.chains_lost == 0
    assert martingale.profit < 0 < flip.profit
    # only the real pair's orders were sent, and the simulations never reached the order path
    assert len(s.adapter.orders) == 2
    assert len(s.chains()) == 2
    await s.stop()


async def test_quotex_first_trade_is_priced_from_the_real_one_and_ends_on_the_minute() -> None:
    s = quotex_rig()
    await s.start()
    await quotex_feed(s, at(11, 4))
    first = [t for t in sim_trades(s, 1) if t.step == 0]
    assert len(first) == 2 and all(t.real_timing for t in first)
    # each started when its real trade was acknowledged: a moment after the decision (orders go
    # one at a time, so the second is a little later) ...
    assert all(at(11) < t.started_at < at(11, 0, 6) for t in first)
    # ... and ended on the whole minute (TIME mode), so the next step starts just after it
    [second] = [t for t in sim_trades(s, 1) if t.step == 1 and not t.real_timing]
    assert at(11, 1) <= second.started_at <= at(11, 1, 2)
    assert all(t.exit > t.entry for t in first)  # a rising price
    await s.stop()


async def test_quotex_rule_is_checked_against_the_real_trades() -> None:
    s = quotex_rig()
    await s.start()
    await quotex_feed(s, at(11, 4))
    orders = s.adapter.orders
    # the fake "broker" lets both the CALL and the PUT win: only the CALL agrees with the prices
    right = sum((o.direction is Direction.CALL) == (o.outcome is TradeOutcome.WON) for o in orders)
    assert 0 < right < len(orders)
    for record in simulations(s):
        assert (record.checked, record.agreed) == (len(orders), right)
    await s.stop()


async def test_quotex_has_no_history_so_a_gap_in_the_stream_cuts_the_chain() -> None:
    s = quotex_rig()
    await s.start()
    await quotex_feed(s, at(11, 0, 20))
    s.adapter.simulate_connection_loss()
    await s.timers.advance_to(at(11, 0, 45))
    s.adapter.simulate_connection_restored()
    await quotex_feed(s, at(11, 4), after=at(11, 0, 46))
    for record in simulations(s):
        assert (record.chains_cut, record.trades, record.profit) == (2, 0, D(0))
    await s.stop()


async def test_a_quotex_session_without_simulations_follows_no_prices() -> None:
    s = quotex_rig(simulations=())
    await s.start()
    await quotex_feed(s, at(11, 1))
    assert simulations(s) == [] and s.adapter.watched == []
    await s.stop()


# Quotex has no price history: a breakout simulation learns the market from the run's first price.
# Candles of a minute from 11:00 as (open, close): five that alternate (a consolidation, known at
# 11:05), two above the range (the breakout, known at 11:07), then a trend going up.
QUOTEX_CANDLES = [
    (100, 101),
    (101, 100),
    (100, 101),
    (101, 100),
    (100, 101),
    (101, 103),
    (103, 105),
    (105, 106),
    (106, 107),
    (107, 108),
    *[(108 + n, 109 + n) for n in range(12)],
]


async def test_a_quotex_breakout_simulation_learns_the_market_from_the_live_prices() -> None:
    s = quotex_rig(
        simulations=(spec(Strategy.FLIP_EVERY_LOSS, OpenRule.BREAKOUT),),
        mode=SessionMode.EVERY_CANDLE,
        max_open_pairs=50,
        max_pairs=None,
        end_time=at(11, 20).time(),
        opens=OpenRule.WINDOW,
    )
    await s.start()
    for number, (opened, closed) in enumerate(QUOTEX_CANDLES):
        start = int(at(11).timestamp()) + number * 60
        for second in range(0, 60, 10):
            await s.timers.advance_to(datetime.fromtimestamp(start + second, UTC))
            s.adapter.push_price(QUOTEX_ASSET, start + second, opened if second < 50 else closed)
            await s.timers.settle(10)
    await s.timers.advance_to(at(11, 20, 5))
    await s.timers.settle()

    [breakout] = simulations(s)
    assert s.run().pairs_opened == 20  # every candle of the window
    # no pair before the breakout was known at 11:07: 13 candles are left of the window
    assert breakout.pairs_opened == 13
    assert breakout.chains_cut == 0 or breakout.trades > 0
    await s.stop()
