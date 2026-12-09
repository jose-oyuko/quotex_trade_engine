"""A trend session's view of the market (Phase 32, decision D-90): the recent prices first, then the
live ones, both into `app/market/watch.py`.

It works before the order path: the scheduler asks it, from memory, whether a pair may open. The
recent prices come over a connection of their own (as a backtest's download does), the live ones
from the broker's price stream. When they cannot be trusted (not read yet, the broker reconnected
and prices were missed, or none arrive any more) they are read again, and until then nothing opens.

A broker with no price history (Quotex, Phase 44) has only the live prices: the market starts empty
and fills as candles end, and it starts empty again after a reconnect, so a pair can open only once
the detector has seen enough candles to find a consolidation. That is slower to start than with the
recent prices, and the same detector after that.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import datetime

import structlog

from app.brokers.base import PriceStream
from app.brokers.errors import BrokerError
from app.brokers.history import PriceHistory
from app.core.clock import Clock
from app.core.tasks import TaskSupervisor
from app.domain.records import SessionRecord
from app.market.detector import WARMUP_CANDLES
from app.market.watch import LiveMarket, MarketNow, MarketPhase

log = structlog.get_logger()

PAGE = 5000  # prices asked for per request
LOAD_TIMEOUT_S = 90.0
STALE_S = 30  # no price for this long: they are read again
YIELD_EVERY = 2000  # prices taken in before the event loop gets a turn


class TrendWatch:
    def __init__(
        self,
        session: SessionRecord,
        *,
        stream: PriceStream,
        history: PriceHistory | None,
        connected_since: Callable[[], datetime | None],
        clock: Clock,
        tasks: TaskSupervisor,
    ) -> None:
        self._session = session
        self._history = history
        self._connected_since = connected_since
        self._clock = clock
        self._tasks = tasks
        self._market: LiveMarket | None = None
        self._early: list[tuple[int, float]] = []  # live prices that came while reading
        self._read_on: datetime | None = None  # the connection the prices were read on
        self._reading: asyncio.Task[None] | None = None
        self.problem: str | None = None  # why the recent prices could not be read
        self.changed = asyncio.Event()  # a candle ended, or the reading finished
        self._unwatch = stream.watch_prices(session.asset, self._on_price)
        self._read_again()

    @property
    def live_only(self) -> bool:
        """No recent prices are read: the market is made of the live prices alone."""
        return self._history is None

    @property
    def loading(self) -> bool:
        return self._reading is not None and not self._reading.done()

    def knows(self, boundary: int) -> bool:
        """Every candle before `boundary` (epoch seconds) is final."""
        return self._market is not None and self._market.knows(boundary)

    def state(self) -> MarketNow:
        if self._market is None:
            text = self.problem or "reading the recent prices"
            return MarketNow(MarketPhase.LOADING, False, text)
        return self._market.now(self._clock.now().timestamp())

    def refresh(self) -> None:
        """Read the recent prices again if what is held cannot be trusted any more."""
        connection = self._connected_since()
        if self.loading or connection is None:  # nothing can open while the broker is away
            return
        market = self._market
        if (
            market is None
            or market.last_epoch is None
            or connection != self._read_on  # connected again: live prices were missed
            or self._clock.now().timestamp() - market.last_epoch > STALE_S
        ):
            self._read_again()

    def close(self) -> None:
        self._unwatch()
        if self._reading is not None:
            self._reading.cancel()

    # --- internals ---

    def _on_price(self, epoch: int, quote: float) -> None:
        if self._market is None:
            self._early.append((epoch, quote))
        elif self._market.add(epoch, quote):
            self.changed.set()

    def _read_again(self) -> None:
        self._market = None
        self._early = []
        self._read_on = self._connected_since()
        if self._history is None:  # nothing to read: start again from the live prices
            self._market = LiveMarket(
                self._session.market, self._session.duration_s, self._session.trend_max_candles
            )
            self._reading = None
            return
        self._reading = self._tasks.spawn(self._read(), name="trend-prices")

    async def _read(self) -> None:
        session = self._session
        try:
            async with asyncio.timeout(LOAD_TIMEOUT_S):
                times, quotes = await self._recent()
            if not times:
                self.problem = f"no recent prices of {session.asset} (is its market open?)"
                return
            market = LiveMarket(session.market, session.duration_s, session.trend_max_candles)
            for number, (epoch, quote) in enumerate(zip(times, quotes, strict=True), start=1):
                market.add(epoch, quote)
                if number % YIELD_EVERY == 0:
                    await asyncio.sleep(0)
            for epoch, quote in self._early:
                market.add(epoch, quote)
            self._early = []
            self._market = market
            self.problem = None
        except (BrokerError, TimeoutError) as exc:
            self.problem = f"the recent prices could not be read: {exc or 'no answer in time'}"
            log.warning("trend_prices_failed", asset=session.asset, error=str(exc)[:200])
        finally:
            self.changed.set()

    async def _recent(self) -> tuple[list[int], list[float]]:
        """The prices of the last `WARMUP_CANDLES` candles, as a backtest starts with."""
        history = self._history
        if history is None:
            return [], []
        length = self._session.duration_s
        end = int(self._clock.now().timestamp())
        start = end - end % length - WARMUP_CANDLES * length
        pages: list[tuple[list[int], list[float]]] = []
        async with history.open() as feed:
            cursor = end
            while cursor >= start:
                page = await feed.page(self._session.asset, start=start, end=cursor, count=PAGE)
                kept = [
                    (t, q)
                    for t, q in zip(page.times, page.quotes, strict=True)
                    if start <= t <= cursor
                ]
                if not kept:
                    break
                pages.append(([t for t, _ in kept], [q for _, q in kept]))
                cursor = kept[0][0] - 1
        pages.reverse()
        return [t for times, _ in pages for t in times], [q for _, quotes in pages for q in quotes]
