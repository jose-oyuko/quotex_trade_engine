"""Several trading sessions running at once (Phase 42, decision D-91): each has its own run, targets
and result; one account, so the kill switch is over all of them. Fake brokers, timers moved by the
test."""

from __future__ import annotations

import asyncio
from dataclasses import replace
from datetime import UTC, datetime, time
from decimal import Decimal
from typing import Any

import pytest

from app.domain.enums import (
    AccountType,
    Broker,
    Direction,
    GroupSource,
    RunEndReason,
    RunState,
    SessionMode,
)
from app.domain.records import SessionRunRecord
from app.engine.errors import (
    AccountSwitchRefusedError,
    BrokerSwitchRefusedError,
    SessionRunActiveError,
)
from app.quotex.base import TradeOutcome
from tests.factories import make_group, make_session, make_session_run
from tests.session_support import SessionRig, make_session_rig

D = Decimal
SECOND_GROUP = 51


def at(hour: int, minute: int = 0, second: int = 0) -> datetime:
    return datetime(2026, 11, 1, hour, minute, second, tzinfo=UTC)


def add_second(s: SessionRig, **overrides: Any) -> None:
    """Session 2, with a hidden group of its own and the same strategy settings as the first."""
    record = make_session(
        id=2,
        name="Second",
        group_id=SECOND_GROUP,
        once_after=s.timers.clock.now(),
        **{"asset": "GBPUSD", **overrides},
    )
    group = replace(
        make_group(telegram_chat_id=None, title="Session: Second", source=GroupSource.SESSION),
        id=SECOND_GROUP,
    )
    settings = replace(s.settings, group_id=SECOND_GROUP)
    s.engine.set_group(group, settings)
    s.engine.set_session(record, settings)


def runs_by_session(s: SessionRig) -> dict[int, SessionRunRecord]:
    return {run.session_id: run for run in s.runs()}


def orders_on(s: SessionRig, asset: str) -> list[Any]:
    return [o for o in s.adapter.orders if o.asset == asset]


async def both_open(*, all_win: bool = False, **overrides: Any) -> SessionRig:
    """Two sessions with the same window: each has opened its first pair."""
    s = make_session_rig()
    add_second(s, **overrides)
    if all_win:
        s.adapter.script_results(*[TradeOutcome.WON] * 4)
    await s.start()
    await s.timers.advance_to(at(11))
    await s.rig.until(lambda: len(s.adapter.orders) == 4)
    return s


async def test_two_sessions_with_the_same_window_both_trade() -> None:
    s = await both_open()

    for asset in ("EURUSD", "GBPUSD"):
        assert [o.direction for o in orders_on(s, asset)] == [Direction.CALL, Direction.PUT]
        assert {t.created_at for t in s.rig.trades(asset)} == {at(11)}  # neither waits
    runs = runs_by_session(s)
    assert {n: (r.state, r.pairs_opened) for n, r in runs.items()} == {
        1: (RunState.RUNNING, 1),
        2: (RunState.RUNNING, 1),
    }
    assert runs[1].id != runs[2].id
    assert {c.session_run_id for c in s.chains()} == {runs[1].id, runs[2].id}
    await s.stop()


async def test_two_sessions_on_the_same_asset_keep_their_results_apart() -> None:
    s = await both_open(all_win=True, asset="EURUSD")
    runs = runs_by_session(s)
    run_of = {c.id: c.session_run_id for c in s.chains()}
    mine = [t for t in s.rig.trades("EURUSD") if run_of[t.chain_id] == runs[1].id]
    assert len(mine) == 2

    for trade in mine:  # only the first session's pair gets its results
        assert trade.broker_order_id is not None
        s.adapter.settle(trade.broker_order_id)
    await s.timers.settle()

    runs = runs_by_session(s)
    assert runs[1].profit > 0
    assert runs[2].profit == 0
    await s.stop()


async def test_one_run_per_session() -> None:
    s = await both_open()
    for session_id in (1, 2):
        with pytest.raises(SessionRunActiveError, match="already running"):
            s.scheduler.start_now(session_id)
    await s.stop()


async def test_stopping_one_session_leaves_the_other_trading() -> None:
    s = await both_open(mode=SessionMode.EVERY_CANDLE, max_open_pairs=10)
    s.scheduler.stop_run(1)

    await s.timers.advance_to(at(11, 5))
    await s.rig.until(lambda: len(orders_on(s, "GBPUSD")) == 4)
    assert len(orders_on(s, "EURUSD")) == 2
    runs = runs_by_session(s)
    assert (runs[1].state, runs[2].state) == (RunState.STOPPING, RunState.RUNNING)
    await s.stop()


async def test_each_session_stops_at_its_own_target() -> None:
    s = await both_open(all_win=True, profit_target=D("0.01"))  # only the second has a target
    for trade in s.rig.trades("GBPUSD"):
        assert trade.broker_order_id is not None
        s.adapter.settle(trade.broker_order_id)
    await s.rig.until(lambda: len(s.scheduler.active_runs) == 1)

    runs = runs_by_session(s)
    assert (runs[2].state, runs[2].end_reason) == (RunState.ENDED, RunEndReason.PROFIT_TARGET)
    assert runs[1].state is RunState.RUNNING
    await s.stop()


async def test_the_kill_switch_ends_every_run() -> None:
    s = await both_open()
    s.engine.manager.engage_kill_switch()
    await s.timers.settle()
    assert {r.state for r in s.runs()} == {RunState.STOPPING}
    s.adapter.settle_all()  # the trades already sent run to their end
    await s.rig.until(lambda: not s.scheduler.active_runs)
    assert {r.end_reason for r in s.runs()} == {RunEndReason.KILL_SWITCH}
    await s.stop()


async def test_stopping_the_engine_ends_every_run() -> None:
    s = await both_open()
    await s.scheduler.stop()
    assert {(r.state, r.end_reason) for r in s.runs()} == {
        (RunState.ENDED, RunEndReason.ENGINE_STOPPED)
    }
    assert s.scheduler.active_runs == []
    await s.stop()


async def test_both_runs_carry_on_after_a_restart() -> None:
    s = make_session_rig(now=at(11, 31))
    add_second(s)
    left = [
        make_session_run(
            session_id=n,
            started_at=at(11),
            updated_at=at(11, 12),
            window_end=at(12),
            state=RunState.RUNNING,
            pairs_opened=3,
        )
        for n in (1, 2)
    ]
    assert s.scheduler.recover(left) == 0
    await s.start()
    await s.timers.advance_to(at(11, 35))
    await s.rig.until(lambda: len(s.adapter.orders) == 4)
    assert {r.id for r in s.runs()} == {r.id for r in left}
    await s.stop()


async def test_a_slow_broker_for_one_asset_does_not_delay_the_other_session() -> None:
    s = make_session_rig()
    add_second(s)
    answer = asyncio.Event()
    prepare = s.adapter.prepare_asset

    async def slow(asset: str, duration_s: int) -> None:
        if asset == "EURUSD":
            await answer.wait()
        await prepare(asset, duration_s)

    s.adapter.prepare_asset = slow
    await s.start()
    await s.timers.advance_to(at(11))
    await s.rig.until(lambda: len(orders_on(s, "GBPUSD")) == 2)
    assert orders_on(s, "EURUSD") == []
    assert {t.created_at for t in s.rig.trades("GBPUSD")} == {at(11)}
    answer.set()
    await s.rig.until(lambda: len(orders_on(s, "EURUSD")) == 2)
    await s.stop()


async def test_a_second_window_opening_later_starts_beside_the_first() -> None:
    s = make_session_rig()
    add_second(s, start_time=time(11, 5), end_time=time(11, 30))
    await s.start()
    await s.timers.advance_to(at(11, 4, 59))
    assert len(s.adapter.orders) == 2
    await s.timers.advance_to(at(11, 5))
    await s.rig.until(lambda: len(orders_on(s, "GBPUSD")) == 2)
    assert len(s.scheduler.active_runs) == 2
    await s.stop()


async def test_the_account_and_the_broker_are_held_while_any_run_is_going() -> None:
    s = await both_open()
    s.scheduler.stop_run(1)
    s.adapter.settle_all()
    await s.rig.until(lambda: len(s.scheduler.active_runs) == 1)
    with pytest.raises(AccountSwitchRefusedError, match="trading session"):
        await s.engine.switch_account(AccountType.REAL)
    assert s.scheduler.runs_on(Broker.QUOTEX) and not s.scheduler.runs_on(Broker.DERIV)
    with pytest.raises(BrokerSwitchRefusedError):
        await s.engine.set_broker_enabled(Broker.QUOTEX, False)
    await s.stop()
