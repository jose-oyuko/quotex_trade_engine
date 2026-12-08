"""The detector on prices as they arrive (Phase 32, decision D-90): may a pair open now?

**The same answer as a backtest.** Prices are made into candles of the trade length and fed to the
detector of `detector.py` one by one, so a trend starts when its breakout is known and ends when the
next consolidation is known, or after `max_candles`, exactly as `app/backtest/replay.py` counts it.

**A candle is final only when a later price arrives.** Until then, or when a candle had no price at
all (a hole), nothing is opened: the last candle read must be the one that just ended.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from app.market.candles import Candle
from app.market.detector import Detector, Direction, MarketRules


class MarketPhase(StrEnum):
    LOADING = "loading"  # the recent prices are being read
    WAITING = "waiting"  # no price yet that closes the last candle
    SEARCHING = "searching"  # no consolidation found, so no breakout to follow
    CONSOLIDATING = "consolidating"
    TRENDING = "trending"


@dataclass(slots=True, frozen=True)
class MarketNow:
    phase: MarketPhase
    may_open: bool
    text: str  # in words, for the owner
    high: float | None = None  # the consolidation's range
    low: float | None = None
    direction: Direction | None = None  # the breakout's
    since: int | None = None  # when the breakout was known (epoch seconds)
    until: int | None = None  # when the trend gets too old to open pairs


class LiveMarket:
    """Feed it prices in time order with `add`; ask `now` what may be done."""

    def __init__(self, rules: MarketRules, length: int, max_candles: int | None) -> None:
        self.length = length
        self._max = max_candles
        self._detector = Detector(rules, length)
        self._candle: list[float] = []  # open, high, low, close, number of prices
        self._start: int | None = None  # of the candle being made
        self._fed_to: int | None = None  # the end of the last candle the detector read
        self.last_epoch: int | None = None

    def add(self, epoch: int, quote: float) -> bool:
        """True when this price ended a candle. One not newer than the last is ignored."""
        if self.last_epoch is not None and epoch <= self.last_epoch:
            return False
        self.last_epoch = epoch
        begins = epoch - epoch % self.length
        if begins == self._start:
            candle = self._candle
            candle[1] = max(candle[1], quote)
            candle[2] = min(candle[2], quote)
            candle[3] = quote
            candle[4] += 1
            return False
        closed = self._start is not None
        if self._start is not None:
            open_, high, low, close, ticks = self._candle
            self._detector.feed(Candle(self._start, open_, high, low, close, int(ticks)))
            self._fed_to = self._start + self.length
        self._start = begins
        self._candle = [quote, quote, quote, quote, 1]
        return closed

    def knows(self, boundary: int) -> bool:
        """Every candle before `boundary` is final."""
        return self._start is not None and self._start >= boundary

    def now(self, moment: float) -> MarketNow:
        boundary = int(moment // self.length) * self.length
        if self._fed_to is None or not self.knows(boundary) or self._fed_to < boundary:
            return MarketNow(
                MarketPhase.WAITING, False, "waiting for the prices that close the last candle"
            )
        cons = self._detector.consolidation
        if cons is not None:
            return MarketNow(
                MarketPhase.CONSOLIDATING,
                False,
                f"consolidating between {cons.low:g} and {cons.high:g}: waiting for a breakout",
                high=cons.high,
                low=cons.low,
            )
        breakout = self._detector.breakout
        if breakout is None:
            return MarketNow(
                MarketPhase.SEARCHING, False, "no consolidation yet: waiting for one to break out"
            )
        until = None if self._max is None else breakout.known + self._max * self.length
        young = until is None or moment < until
        way = f"trending {breakout.direction}"
        return MarketNow(
            MarketPhase.TRENDING,
            young,
            f"{way}: opening pairs"
            if young
            else f"{way}, but older than {self._max} candles: waiting for the next breakout",
            direction=breakout.direction,
            since=breakout.known,
            until=until,
        )
