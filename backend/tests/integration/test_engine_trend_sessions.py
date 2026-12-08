"""Trend sessions live (Phase 32, decision D-90): pairs open only while a trend is on, seen on the
recent prices and then on the live ones. Fake Deriv, scripted prices, timers moved by the test."""

from __future__ import annotations

import asyncio
import contextlib
from collections.abc import AsyncIterator
from contextlib import AbstractAsyncContextManager
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from app.brokers.base import ConnectionState
from app.brokers.history import NamedAsset, PriceFeed, PriceHistoryError, TickPage
from app.domain.enums import Broker, OpenRule, RunEndReason, RunState, SessionMode
from app.market.watch import MarketPhase
from tests.session_support import SessionRig, make_session_rig

D = Decimal
ASSET = "R_75"


def at(hour: int, minute: int = 0, second: int = 0) -> datetime:
    return datetime(2026, 11, 1, hour, minute, second, tzinfo=UTC)


T11 = int(at(11).timestamp())

# One candle a minute from 11:00, as (open, close). Before 11:00: flat, then five that alternate
# between 100 and 101 (10:55 to 10:59), known as a consolidation at 11:00.
BEFORE = [(100.0, 100.0)] * 95 + [(100, 101), (101, 100), (100, 101), (101, 100), (100, 101)]
LIVE = [
    (101, 103),  # 11:00 above the range
    (103, 105),  # 11:01 and again: the breakout is known at 11:02
    (105, 106),
    (106, 107),
    (107, 108),  # 11:04 the trend, up
    (108, 107),
    (107, 108),
    (108, 107),
    (107, 108),  # 11:08 five alternate: a consolidation is known at 11:09
    (108, 107),
    (107, 108),
]


def prices(length: int = 60) -> list[tuple[int, float]]:
    """Three prices a candle: its open, its middle and its close."""
    first = T11 - len(BEFORE) * length
    found: list[tuple[int, float]] = []
    for number, (opened, closed) in enumerate([*BEFORE, *LIVE, (108, 108)]):
        start = first + number * length
        found += [(start, opened), (start + length // 2, closed), (start + length - 1, closed)]
    return found


class ScriptedHistory:
    """The recent prices, as Deriv's public service would give them: only up to `end`."""

    def __init__(self) -> None:
        self.reads = 0
        self.fail: str | None = None
        self.stops_at: int | None = None  # no price after this second, anywhere
        self.length = 60  # of the scripted candles
        self.held: asyncio.Event | None = None  # the answer waits for it, as a long download does

    def open(self) -> AbstractAsyncContextManager[PriceFeed]:
        return self._opened()

    @contextlib.asynccontextmanager
    async def _opened(self) -> AsyncIterator[PriceFeed]:
        self.reads += 1
        if self.fail is not None:
            raise PriceHistoryError(self.fail)
        yield self

    async def page(self, asset: str, *, start: int, end: int, count: int) -> TickPage:
        if self.held is not None:
            await self.held.wait()
        last = end if self.stops_at is None else min(end, self.stops_at)
        found = [(t, q) for t, q in prices(self.length) if start <= t <= last][-count:]
        return TickPage([t for t, _ in found], [q for _, q in found])

    async def assets(self) -> list[NamedAsset]:
        return []


def trend_rig(**overrides: Any) -> tuple[SessionRig, ScriptedHistory]:
    history = ScriptedHistory()
    values: dict[str, Any] = {
        "broker": Broker.DERIV,
        "asset": ASSET,
        "duration_s": 60,
        "mode": SessionMode.EVERY_CANDLE,
        "max_open_pairs": 50,
        "opens": OpenRule.BREAKOUT,
        **overrides,
    }
    rig = make_session_rig(with_deriv=True, price_history=history, hold_results=False, **values)
    return rig, history


async def play(s: SessionRig, upto: datetime, *, after: datetime | None = None) -> None:
    """Time goes by and the live prices arrive, each at its own second."""
    assert s.rig.deriv is not None
    first = (after or at(11)).timestamp()
    for epoch, quote in prices():
        if first <= epoch <= upto.timestamp():
            await s.timers.advance_to(datetime.fromtimestamp(epoch, UTC))
            s.rig.deriv.push_price(ASSET, epoch, quote)
            await s.timers.settle()
    await s.timers.advance_to(upto)


def pair_times(s: SessionRig) -> list[str]:
    """The minute each pair opened in."""
    assert s.rig.deriv is not None
    chains = {c.pair_no: c.created_at for c in s.chains()}
    return [chains[number].strftime("%H:%M") for number in sorted(chains) if number is not None]


async def test_pairs_open_only_from_the_breakout_to_the_next_consolidation() -> None:
    s, _ = trend_rig()
    await s.start()

    await play(s, at(11, 1, 59))
    assert s.chains() == []  # consolidating, then one candle above the range: not yet
    now = s.scheduler.market_now(1)
    assert (now.phase, now.may_open) == (MarketPhase.CONSOLIDATING, False)
    assert "waiting for a breakout" in (s.run().note or "")

    await play(s, at(11, 8, 59), after=at(11, 2))
    assert pair_times(s) == ["11:02", "11:03", "11:04", "11:05", "11:06", "11:07", "11:08"]
    assert s.scheduler.market_now(1).direction == "up"
    assert "trending up" in (s.run().note or "")

    await play(s, at(11, 10, 30), after=at(11, 9))
    assert len(pair_times(s)) == 7  # a new consolidation: nothing more
    run = s.run()
    assert (run.state, run.pairs_opened, run.rounds_skipped) == (RunState.RUNNING, 7, 0)
    await s.stop()


async def test_a_trend_stops_opening_when_it_is_older_than_the_limit() -> None:
    s, _ = trend_rig(trend_max_candles=2)
    await s.start()
    await play(s, at(11, 8, 30))
    assert pair_times(s) == ["11:02", "11:03"]
    assert "older than 2 candles" in (s.run().note or "")
    await s.stop()


async def test_a_trend_already_on_when_the_run_starts_is_traded_at_once() -> None:
    s, _ = trend_rig(start_time=at(11, 4).time())
    await s.start()
    await play(s, at(11, 4, 30))
    assert pair_times(s) == ["11:04"]
    await s.stop()


async def test_a_long_read_at_the_start_does_not_cost_a_long_candle() -> None:
    # 15-minute candles need a day of prices, read in 40 s from Deriv: the breakout is known at
    # 11:30, so a run starting at 12:00 is in a trend and must not wait until 12:15
    s, history = trend_rig(duration_s=900, start_time=at(12).time(), end_time=at(14).time())
    history.length = 900
    history.held = asyncio.Event()
    await s.start()
    await s.timers.advance_to(at(12, 0, 40))
    assert s.chains() == []  # still reading
    history.held.set()
    await s.timers.settle()
    assert pair_times(s) == ["12:00"]
    await s.stop()


async def test_one_pair_at_a_time_waits_for_the_trend_too() -> None:
    s, _ = trend_rig(mode=SessionMode.SEQUENTIAL, pause_s=60)
    await s.start()
    await play(s, at(11, 1, 59))
    assert s.chains() == []
    await play(s, at(11, 2, 30), after=at(11, 2))
    assert pair_times(s) == ["11:02"]
    await s.stop()


async def test_a_silent_stream_is_made_up_for_by_reading_the_prices_again() -> None:
    s, history = trend_rig()
    await s.start()
    await play(s, at(11, 2, 30))
    await s.timers.advance_to(at(11, 5, 30))  # no live price, but the recent ones can be read
    assert history.reads > 1
    assert len(pair_times(s)) >= 2
    await s.stop()


async def test_nothing_opens_while_no_price_arrives_at_all() -> None:
    s, history = trend_rig()
    await s.start()
    await play(s, at(11, 2, 30))  # trading
    history.stops_at = int(at(11, 2, 30).timestamp())  # as when the market closes
    await s.timers.advance_to(at(11, 8))  # and the stream goes silent
    assert pair_times(s) == ["11:02"]
    assert s.scheduler.market_now(1).may_open is False
    assert history.reads > 1  # the prices were read again, in case the stream had dropped
    await s.stop()


async def test_after_a_reconnect_the_recent_prices_are_read_again() -> None:
    s, history = trend_rig()
    await s.start()
    await play(s, at(11, 2, 30))
    assert history.reads == 1
    assert s.rig.deriv is not None
    await s.rig.deriv.disconnect()
    await s.timers.advance_to(at(11, 3, 40))
    await s.rig.deriv.connect()
    await play(s, at(11, 5, 30), after=at(11, 3, 59))
    assert history.reads == 2
    assert pair_times(s) == ["11:02", "11:04", "11:05"]  # 11:03: not connected
    await s.stop()


async def test_when_the_recent_prices_cannot_be_read_the_run_says_so_and_tries_again() -> None:
    s, history = trend_rig()
    history.fail = "Deriv's price service did not answer in time."
    await s.start()
    await play(s, at(11, 3, 30))
    assert s.chains() == []
    assert "could not be read" in (s.run().note or "")
    history.fail = None
    await play(s, at(11, 5, 30), after=at(11, 3, 59))
    assert pair_times(s)[0] == "11:04"
    await s.stop()


async def test_prices_are_followed_only_while_a_run_needs_them() -> None:
    s, _ = trend_rig(profit_target=D("100.00"))
    assert s.rig.deriv is not None
    await s.start()
    await s.timers.advance_to(at(10, 59, 30))
    assert s.rig.deriv.watched == []
    await play(s, at(11, 2, 30))
    assert s.rig.deriv.watched == [ASSET]
    s.scheduler.stop_run()
    await s.rig.until(lambda: s.scheduler.active_run is None)
    assert s.rig.deriv.watched == [] and s.scheduler.market_now(1) is None
    assert s.run().end_reason is RunEndReason.STOPPED
    assert s.rig.deriv.state is ConnectionState.CONNECTED
    await s.stop()


async def test_a_session_that_opens_all_through_its_window_never_asks_for_prices() -> None:
    s, history = trend_rig(opens=OpenRule.WINDOW)
    await s.start()
    await play(s, at(11, 1, 30))
    assert pair_times(s) == ["11:00", "11:01"]
    assert history.reads == 0 and s.scheduler.market_now(1) is None
    await s.stop()
