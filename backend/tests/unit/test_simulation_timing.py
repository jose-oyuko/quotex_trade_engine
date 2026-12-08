"""What the simulator learns from the real run's trades (decision D-92)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from app.domain.enums import Direction, TradeStatus
from app.domain.ids import new_id
from app.sessions.simulate import ORDER_DELAY_S, STEP_GAP_S, RealTrades
from tests.factories import make_trade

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
    assert found == (int(START.timestamp()) + 1, None)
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
