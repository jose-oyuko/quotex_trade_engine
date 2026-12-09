"""What the simulator learns from the real run's trades (decision D-92)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from app.brokers.base import PricedTrade
from app.domain.enums import Direction, TradeStatus
from app.domain.ids import new_id
from app.sessions.simulate import ORDER_DELAY_S, STEP_GAP_S, PriceTape, RealTrades
from tests.factories import make_trade
from tests.signal_support import ManualClock

START = datetime(2026, 11, 1, 11, 0, 0, tzinfo=UTC)


def opened(real: RealTrades, chain: object, step: int, after_s: float) -> None:
    trade = make_trade(chain, 50, step=step, opened_at=START + timedelta(seconds=after_s))
    real.opened(trade)


def test_the_delays_are_measured_and_the_same_moment_is_found() -> None:
    real, chain = RealTrades(60), new_id()
    assert (real.order_delay, real.step_gap) == (ORDER_DELAY_S, STEP_GAP_S)
    real.leg(chain, Direction.PUT, START)
    opened(real, chain, 0, 1.5)
    opened(real, chain, 1, 64.0)  # the first ended at 11:01:01
    assert (real.order_delay, real.step_gap) == (1.5, 3.0)
    candle = real.candle(START)
    found = real.find(candle, Direction.PUT, 0, START.timestamp() + 0.6)
    assert found == (START.timestamp() + 1.5, None)
    assert real.find(candle, Direction.CALL, 0, START.timestamp()) is None  # the other leg
    assert real.find(candle, Direction.PUT, 1, START.timestamp() + 300) is None  # too far apart


def test_an_impossible_gap_is_not_learnt() -> None:
    real, chain = RealTrades(60), new_id()
    real.leg(chain, Direction.CALL, START)
    opened(real, chain, 0, 0.5)
    opened(real, chain, 1, 15.0)  # before the first trade could have ended
    assert real.step_gap == STEP_GAP_S


def test_a_real_win_gives_the_exact_payout() -> None:
    real = RealTrades(60)
    won = make_trade(new_id(), 50, status=TradeStatus.WON, profit=Decimal("0.95"))
    real.settled(won)
    assert real.win_ratio == Decimal("0.95") / won.stake


def next_whole_minute(acked_at: float, duration_s: int) -> PricedTrade:
    """A broker that ends a trade at the next whole candle, as Quotex does."""
    end = (int(acked_at) // duration_s + 1) * duration_s
    return PricedTrade(int(acked_at) - 1, end, float(end))


def test_a_brokers_own_end_rule_decides_the_gap_that_is_learnt() -> None:
    real, chain = RealTrades(60, next_whole_minute), new_id()
    real.leg(chain, Direction.PUT, START)
    opened(real, chain, 0, 0.7)  # acknowledged at :00.7, so it ends at :01:00
    opened(real, chain, 1, 61.9)  # the next step 1.9 s after that end (not after 0.7 + 60)
    assert real.step_gap == pytest.approx(1.9)
    candle = real.candle(START)
    found = real.find(candle, Direction.PUT, 1, START.timestamp() + 61.0)
    assert found is not None and found[0] == START.timestamp() + 61.9


def test_the_defaults_are_the_brokers_own_until_the_run_has_measured_some() -> None:
    real = RealTrades(60, order_delay_s=1.8, step_gap_s=0.95)
    assert (real.order_delay, real.step_gap) == (1.8, 0.95)


async def _never(seconds: float) -> None:
    raise AssertionError("nothing should be waited for")


def tape(history: object | None = None) -> PriceTape:
    t = PriceTape(
        "EURUSD",
        stream=None,
        connected_since=lambda: START,
        history=history,  # type: ignore[arg-type]
        clock=ManualClock(START + timedelta(minutes=5)),
        sleep=_never,
    )
    for second in range(0, 180):  # one price a second from 11:00:10: the first the run saw
        t._on_price(int(START.timestamp()) + 10 + second, 100.0 + second)
    return t


async def test_without_a_history_the_first_trade_may_begin_just_before_the_first_price() -> None:
    first = int(START.timestamp()) + 10
    found = await tape().entry_exit(first - 1, first + 60)
    assert found == (100.0, 160.0)  # the first price seen, and the latest at the end


async def test_but_not_more_than_a_moment_before_it() -> None:
    first = int(START.timestamp()) + 10
    assert await tape().entry_exit(first - 3, first + 60) is None
