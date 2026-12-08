"""The detector on prices as they arrive (Phase 32): the same moments as a backtest, and nothing
opened on prices that are not there."""

from __future__ import annotations

import random
from dataclasses import replace
from datetime import UTC, date, datetime, time
from decimal import Decimal

import pytest

from app.backtest.replay import BacktestSetup, Prices, StrategySetup, trend_spans
from app.domain.enums import OpenRule, SessionMode, Strategy
from app.market.detector import PATTERN_DEFAULTS, WARMUP_CANDLES, MarketRules, Pattern
from app.market.watch import LiveMarket, MarketPhase

T0 = 1_700_000_040 - 1_700_000_040 % 3600  # a whole hour
HOURS = 12


def wandering(seed: int, *, holes: int = 0) -> tuple[list[int], list[float]]:
    """A random walk, one price a second, with `holes` stretches of a few minutes missing."""
    rng = random.Random(seed)  # noqa: S311 - made-up prices
    price = 1000.0
    times, quotes = [], []
    missing: set[int] = set()
    for _ in range(holes):
        start = rng.randrange(WARMUP_CANDLES * 60, HOURS * 3600 - 600)
        missing.update(range(start, start + rng.randrange(30, 400)))
    for second in range(HOURS * 3600):
        price += rng.gauss(0, 0.4)
        if second not in missing:
            times.append(T0 + second)
            quotes.append(round(price, 2))
    return times, quotes


def setup(rules: MarketRules, length: int, max_candles: int | None) -> BacktestSetup:
    return BacktestSetup(
        asset="R_75",
        first_day=date(2023, 11, 15),
        last_day=date(2023, 11, 15),
        start_time=time(0, 0),
        end_time=time(23, 0),
        timezone="UTC",
        weekdays=(0, 1, 2, 3, 4, 5, 6),
        duration_s=length,
        mode=SessionMode.EVERY_CANDLE,
        pause_s=0,
        max_open_pairs=1,
        max_pairs=None,
        profit_target=None,
        loss_limit=None,
        base_stake=Decimal(1),
        strategies=(StrategySetup(Strategy.FLIP_EVERY_LOSS, 0, ()),),
        opens=(OpenRule.BREAKOUT,),
        market=rules,
        trend_max_candles=max_candles,
    )


@pytest.mark.parametrize("pattern", list(Pattern))
@pytest.mark.parametrize(("max_candles", "holes"), [(20, 0), (3, 0), (None, 6)])
def test_it_opens_at_exactly_the_moments_a_backtest_opens(
    pattern: Pattern, max_candles: int | None, holes: int
) -> None:
    length = 60
    times, quotes = wandering(seed=7 + holes, holes=holes)
    first = T0 + WARMUP_CANDLES * length  # where trading starts, after the warm-up
    last = T0 + HOURS * 3600 - length
    chosen = setup(PATTERN_DEFAULTS[pattern], length, max_candles)
    spans = trend_spans(Prices(times, quotes, [(times[0], times[-1])]), chosen, first, last)

    market = LiveMarket(PATTERN_DEFAULTS[pattern], length, max_candles)
    fed = 0
    opened = checked = 0
    for boundary in range(first, last, length):
        while fed < len(times) and times[fed] <= boundary:  # the prices that had arrived by then
            market.add(times[fed], quotes[fed])
            fed += 1
        for moment in (boundary, boundary + 3.5):
            expected = any(a <= moment < b for a, b in spans)
            if not market.knows(boundary):  # a hole: the candle that ends here is not there yet
                assert not market.now(moment).may_open
                continue
            assert market.now(moment).may_open is expected, datetime.fromtimestamp(moment, UTC)
            opened += expected
            checked += 1
    assert checked > 500
    assert opened > 0, "the test must see the market open"
    assert opened < checked, "and stay shut"


# --- on hand-made candles: five that alternate between 100 and 101, then up ---

UP_DOWN = [(100.0, 101.0), (101.0, 100.0)]
CONSOLIDATION = [*UP_DOWN, *UP_DOWN, (100.0, 101.0)]
BREAKOUT = [(101.0, 103.0), (103.0, 105.0)]


def feed(market: LiveMarket, candles: list[tuple[float, float]], first: int = 0) -> int:
    """Two prices a candle (its open and close), then the next candle's first price. Returns the
    moment the last candle ended."""
    for number, (opened, closed) in enumerate(candles, start=first):
        market.add(T0 + number * 60, opened)
        market.add(T0 + number * 60 + 59, closed)
    end = T0 + (first + len(candles)) * 60
    market.add(end, candles[-1][1])
    return end


def test_it_says_what_the_market_is_doing_and_when_pairs_may_open() -> None:
    market = LiveMarket(MarketRules(), 60, 3)
    assert market.now(T0).phase is MarketPhase.WAITING

    end = feed(market, CONSOLIDATION)
    now = market.now(end)
    assert (now.phase, now.may_open, now.low, now.high) == (
        MarketPhase.CONSOLIDATING,
        False,
        100.0,
        101.0,
    )
    assert "between 100 and 101" in now.text

    end = feed(market, BREAKOUT, first=5)
    now = market.now(end)
    assert (now.phase, now.may_open, now.direction, now.since) == (
        MarketPhase.TRENDING,
        True,
        "up",
        end,
    )
    assert now.until == end + 3 * 60

    for number in range(7, 10):  # the trend goes on, and gets old
        end = feed(market, [(105.0 + number, 106.0 + number)], first=number)
    old = market.now(end)
    assert (old.phase, old.may_open) == (MarketPhase.TRENDING, False)
    assert "older than 3 candles" in old.text


def test_nothing_opens_until_the_candle_that_just_ended_has_been_read() -> None:
    market = LiveMarket(MarketRules(), 60, 20)
    end = feed(market, CONSOLIDATION + BREAKOUT)
    assert market.now(end).may_open
    # a minute later no price has arrived yet: the next candle is not known to be over
    assert market.now(end + 60).phase is MarketPhase.WAITING
    assert not market.now(end + 60).may_open
    # a price from two minutes on: a whole candle had none, so nothing is guessed across it
    market.add(end + 185, 106.0)
    assert not market.now(end + 185).may_open


def test_an_old_or_repeated_price_changes_nothing() -> None:
    market = LiveMarket(MarketRules(), 60, 20)
    end = feed(market, CONSOLIDATION + BREAKOUT)
    assert market.add(end, 1.0) is False and market.add(end - 30, 1.0) is False
    assert market.last_epoch == end and market.now(end).may_open


def test_without_a_limit_a_trend_never_gets_old() -> None:
    market = LiveMarket(replace(MarketRules(), breakout_candles=2), 60, None)
    end = feed(market, CONSOLIDATION + BREAKOUT)
    assert market.now(end).until is None and market.now(end).may_open
