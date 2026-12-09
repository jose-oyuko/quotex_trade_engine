"""The real Quotex adapter: all the decisions, none of the library details.

It owns the connection life cycle (connect, watch, reconnect with backoff), the safety checks
(account must match, asset must be open, amounts must be sane) and the in-memory reads the hot path
relies on. It reaches Quotex only through `QuotexClient` (see client.py).

Things worth knowing:
- Orders are sent **one at a time**: pyquotex has a single shared "order confirmed" slot, so two
  orders in flight at once could be handed each other's confirmation. The lock covers send to
  confirmation only (normally tens to a few hundred milliseconds), never the wait for the result.
- Results are awaited by event, never by sleeping (D-13).
- Nothing here blocks the event loop and no database is touched (D-4, D-14).
- Prices can be followed (`watch_prices`, decision D-93): the library keeps the ticks it receives in
  memory, so a small loop reads what is new and passes on one price for every second, as the
  price of the end of that second. Quotex's ticks carry Quotex's own clock, which is not always
  this PC's: the difference is estimated from the ticks and used when a trade is placed on them.
"""

from __future__ import annotations

import asyncio
import math
import random
from collections import deque
from collections.abc import Awaitable, Callable
from datetime import datetime
from decimal import Decimal
from statistics import median

import structlog

from app.brokers.base import AssetOffer, PricedTrade, PriceListener
from app.brokers.errors import BrokerError, LoginRejectedError
from app.core.backoff import BackoffPolicy, backoff_delay
from app.core.clock import Clock
from app.core.tasks import TaskSupervisor
from app.domain.enums import AccountType, Broker, Direction
from app.domain.ids import new_id
from app.domain.records import BalanceSnapshotRecord
from app.events.bus import EventBus
from app.events.types import BalanceUpdated, ConnectionChanged
from app.quotex.base import (
    BalanceSnapshot,
    ConnectionState,
    OrderAck,
    TradeResult,
    classify_profit,
    validate_order,
)
from app.quotex.client import QuotexClient
from app.quotex.errors import (
    AccountMismatchError,
    AssetClosedError,
    NotConnectedError,
    QuotexConnectionError,
    RealAccountNotAllowedError,
)
from app.quotex.expiry import quotex_priced_trade
from app.quotex.parsing import (
    balance_from_payload,
    find_instrument,
    instrument_is_open,
    instrument_payout,
)

log = structlog.get_logger()

Sleep = Callable[[float], Awaitable[None]]

PRICE_POLL_S = 0.2  # how often the ticks the library holds are read
PRICE_RETRY_S = 15.0  # an asset whose prices would not start is tried again after this
FOLLOW_LENGTH_S = 60  # the length an asset's price subscription is made with, when nobody traded it
OFFSET_SAMPLES = 60  # ticks the clock difference is estimated from
OFFSET_MIN_SAMPLES = 5


class PyQuotexAdapter:
    def __init__(
        self,
        client_factory: Callable[[], QuotexClient],
        *,
        tasks: TaskSupervisor,
        clock: Clock,
        bus: EventBus | None = None,
        account_type: AccountType = AccountType.DEMO,
        allow_real: bool = False,
        backoff: BackoffPolicy | None = None,
        connect_timeout_s: float = 45.0,
        ack_timeout_s: float = 10.0,
        monitor_interval_s: float = 1.0,
        time_mode: str = "TIME",
        price_poll_s: float = PRICE_POLL_S,
        sleep: Sleep = asyncio.sleep,
        rng: Callable[[], float] = random.random,
    ) -> None:
        if account_type is AccountType.REAL and not allow_real:
            raise RealAccountNotAllowedError("real trading is not enabled")
        self._client_factory = client_factory
        self._tasks = tasks
        self._clock = clock
        self._bus = bus
        self._account_type = account_type
        self._allow_real = allow_real
        self._backoff = backoff or BackoffPolicy()
        self._connect_timeout_s = connect_timeout_s
        self._ack_timeout_s = ack_timeout_s
        self._monitor_interval_s = monitor_interval_s
        self._time_mode = time_mode.upper()
        self._price_poll_s = price_poll_s
        self._sleep = sleep
        self._rng = rng

        self._state = ConnectionState.DISCONNECTED
        self._client: QuotexClient | None = None
        self._connected_since: datetime | None = None
        self._login_problem: str | None = None
        self._wanted = False
        self._monitor: asyncio.Task[None] | None = None
        self._order_lock = asyncio.Lock()
        self._prepared: set[tuple[str, int]] = set()
        self._last_published_balance: Decimal | None = None
        # following prices (decision D-93)
        self._watchers: dict[str, set[PriceListener]] = {}
        self._price_loop: asyncio.Task[None] | None = None
        self._connections = 0  # connections made: tells a new one from the one the prices follow
        self._price_connection = 0
        self._followed: set[str] = set()
        self._retry_at: dict[str, float] = {}
        self._last_tick: dict[str, float] = {}  # Quotex's time of the newest tick read, per asset
        self._making: dict[
            str, tuple[int, float]
        ] = {}  # the second being made and its latest price
        self._offsets: deque[float] = deque(maxlen=OFFSET_SAMPLES)

    # ---- state -------------------------------------------------------------------------------

    @property
    def state(self) -> ConnectionState:
        return self._state

    @property
    def account_type(self) -> AccountType:
        return self._account_type

    @property
    def connected_since(self) -> datetime | None:
        return self._connected_since

    @property
    def login_problem(self) -> str | None:
        return self._login_problem

    def _set_state(self, state: ConnectionState, detail: str | None = None) -> None:
        if state is self._state and detail is None:
            return
        changed = state is not self._state
        self._state = state
        log.info("quotex_state", state=state.value, detail=detail)
        if changed and self._bus is not None:
            self._bus.publish(
                ConnectionChanged(
                    occurred_at=self._clock.now(),
                    component="quotex",
                    connected=state is ConnectionState.CONNECTED,
                    detail=detail or state.value,
                )
            )

    # ---- connection life cycle ---------------------------------------------------------------

    async def connect(self, *, retry_forever: bool = False) -> None:
        if self._monitor is not None:
            return
        self._wanted = True
        self._login_problem = None
        self._set_state(ConnectionState.CONNECTING)
        attempt = 0
        while True:
            try:
                await self._establish()
                break
            except QuotexConnectionError as exc:
                refused = isinstance(exc, LoginRejectedError)
                if not retry_forever or not self._wanted or refused:
                    # a login only the owner can fix (an e-mailed PIN) is not retried (D-81)
                    self._wanted = False
                    if refused:
                        self._login_problem = str(exc)
                    self._set_state(ConnectionState.DISCONNECTED, str(exc))
                    raise
                delay = backoff_delay(attempt, self._backoff, self._rng)
                attempt += 1
                log.warning("quotex_connect_failed", attempt=attempt, retry_in_s=round(delay, 2))
                await self._sleep(delay)
        self._monitor = self._tasks.spawn(self._watch(), name="quotex_monitor")

    async def disconnect(self) -> None:
        self._wanted = False
        monitor, self._monitor = self._monitor, None
        if monitor is not None:
            monitor.cancel()
            await asyncio.gather(monitor, return_exceptions=True)
        await self._drop_client()
        self._set_state(ConnectionState.DISCONNECTED)

    async def _establish(self) -> None:
        """One connection attempt: new client, log in, warm up. Raises QuotexConnectionError."""
        client = self._client_factory()
        try:
            async with asyncio.timeout(self._connect_timeout_s):
                await client.connect(demo=self._account_type is AccountType.DEMO)
                await client.warm_up()
        except BaseException as exc:
            await _close_quietly(client)
            if isinstance(exc, QuotexConnectionError | asyncio.CancelledError):
                raise
            if isinstance(exc, Exception):
                raise QuotexConnectionError(f"{type(exc).__name__}: {exc}") from exc
            raise
        self._client = client
        self._prepared.clear()
        self._connections += 1
        self._connected_since = self._clock.now()
        self._set_state(ConnectionState.CONNECTED)

    async def _drop_client(self) -> None:
        client, self._client = self._client, None
        self._connected_since = None
        if client is not None:
            await _close_quietly(client)

    async def _watch(self) -> None:
        """Notice a lost connection, reconnect with backoff, and publish balance changes."""
        while self._wanted:
            await asyncio.sleep(self._monitor_interval_s)
            try:
                client = self._client
                if client is None or not client.is_connected():
                    await self._reconnect()
                else:
                    self._publish_balance_if_changed()
            except Exception:
                log.error("quotex_monitor_error", exc_info=True)

    async def _reconnect(self) -> None:
        log.warning("quotex_connection_lost")
        self._set_state(ConnectionState.RECONNECTING, "connection lost")
        await self._drop_client()
        attempt = 0
        while self._wanted:
            try:
                await self._establish()
                return
            except LoginRejectedError as exc:
                self._wanted = False  # more attempts cannot fix it: the owner must act (D-81)
                self._login_problem = str(exc)
                self._set_state(ConnectionState.DISCONNECTED, str(exc))
                log.error("quotex_login_needs_owner", error=str(exc))
                return
            except QuotexConnectionError as exc:
                delay = backoff_delay(attempt, self._backoff, self._rng)
                attempt += 1
                log.warning(
                    "quotex_reconnect_failed",
                    attempt=attempt,
                    retry_in_s=round(delay, 2),
                    error=str(exc),
                )
                await self._sleep(delay)

    # ---- account -----------------------------------------------------------------------------

    def set_real_allowed(self, allowed: bool) -> None:
        self._allow_real = allowed

    async def set_account_type(self, account_type: AccountType) -> None:
        if account_type is AccountType.REAL and not self._allow_real:
            raise RealAccountNotAllowedError("real trading is not enabled")
        if account_type is self._account_type:
            return
        client = self._client
        if client is not None:
            await client.change_account(demo=account_type is AccountType.DEMO)
        self._account_type = account_type
        self._last_published_balance = None

    def balance(self) -> BalanceSnapshot | None:
        client = self._client
        if client is None:
            return None
        amount = balance_from_payload(client.balance_payload(), self._account_type)
        if amount is None:
            return None
        return BalanceSnapshot(self._account_type, amount, self._clock.now())

    async def refresh_balance(self) -> BalanceSnapshot:
        client = self._require_client()
        snapshot = self.balance()
        if snapshot is None:
            await client.wait_for_balance(self._ack_timeout_s)
            snapshot = self.balance()
        if snapshot is None:
            raise QuotexConnectionError("Quotex did not provide a balance")
        return snapshot

    def _publish_balance_if_changed(self) -> None:
        snapshot = self.balance()
        if snapshot is None or snapshot.balance == self._last_published_balance:
            return
        self._last_published_balance = snapshot.balance
        if self._bus is not None:
            self._bus.publish(
                BalanceUpdated(
                    occurred_at=snapshot.taken_at,
                    snapshot=BalanceSnapshotRecord(
                        id=new_id(),
                        taken_at=snapshot.taken_at,
                        account_type=snapshot.account_type,
                        balance=snapshot.balance,
                        broker=Broker.QUOTEX,
                    ),
                )
            )

    # ---- market data (memory only) -----------------------------------------------------------

    def payout(self, asset: str, minutes: int) -> int | None:
        client = self._client
        if client is None:
            return None
        row = find_instrument(client.instruments(), asset)
        return None if row is None else instrument_payout(row, minutes)

    def is_open(self, asset: str) -> bool:
        client = self._client
        if client is None:
            return False
        row = find_instrument(client.instruments(), asset)
        return row is not None and instrument_is_open(row)

    def order_refusal(self, asset: str, duration_s: int) -> str | None:
        """Quotex's closed or unknown assets are refused when the order is placed (unchanged)."""
        return None

    def catalogue(self) -> list[AssetOffer]:
        """Quotex's asset list is not offered to the dashboard: its assets are typed."""
        return []

    async def prepare_asset(self, asset: str, duration_s: int) -> None:
        client = self._require_client()
        key = (asset, duration_s)
        if key in self._prepared:
            return
        await client.prepare_asset(asset, duration_s, self._ack_timeout_s)
        self._prepared.add(key)

    # ---- following prices (decision D-93) ----------------------------------------------------

    def watch_prices(self, asset: str, listener: PriceListener) -> Callable[[], None]:
        watchers = self._watchers.setdefault(asset, set())
        watchers.add(listener)
        if self._price_loop is None or self._price_loop.done():
            self._price_loop = self._tasks.spawn(self._follow_prices(), name="quotex_prices")

        def stop() -> None:
            watchers.discard(listener)

        return stop

    @property
    def clock_offset_s(self) -> float:
        """Quotex's clock minus this PC's, as the ticks show it (their travel time included); 0
        until enough ticks have been seen."""
        if len(self._offsets) < OFFSET_MIN_SAMPLES:
            return 0.0
        return median(self._offsets)

    def price_trade(self, acked_at: float, duration_s: int) -> PricedTrade:
        """Where the prices of a trade acknowledged at `acked_at` are read (decision D-93)."""
        return quotex_priced_trade(
            acked_at, duration_s, offset_s=self.clock_offset_s, time_mode=self._time_mode
        )

    async def _follow_prices(self) -> None:
        while any(self._watchers.values()):  # no await between this test and the end of the task
            client = self._client
            if client is not None and self._state is ConnectionState.CONNECTED:
                try:
                    await self._read_prices(client)
                except Exception:
                    log.error("quotex_prices_failed", exc_info=True)  # the loop must not end
            await self._sleep(self._price_poll_s)

    async def _read_prices(self, client: QuotexClient) -> None:
        if self._connections != self._price_connection:
            # a new connection: the library's list of ticks is new, and some were missed (D-28)
            self._price_connection = self._connections
            self._followed.clear()
            self._last_tick.clear()
            self._making.clear()
        for asset in sorted(a for a, listeners in self._watchers.items() if listeners):
            if asset not in self._followed:
                if self._clock.monotonic_ns() / 1e9 < self._retry_at.get(asset, 0.0):
                    continue
                try:
                    if not any(prepared == asset for prepared, _ in self._prepared):
                        await self.prepare_asset(asset, FOLLOW_LENGTH_S)
                except BrokerError as exc:
                    log.warning("quotex_prices_not_started", asset=asset, error=str(exc))
                    self._retry_at[asset] = self._clock.monotonic_ns() / 1e9 + PRICE_RETRY_S
                    continue
                self._followed.add(asset)
            self._pass_on(asset, client)

    def _pass_on(self, asset: str, client: QuotexClient) -> None:
        """Hand on one price for each second that has ended: the latest tick of that second, as
        the price at its end (so "the latest price at or before a moment" is the last tick before
        it)."""
        ticks = client.new_prices(asset, self._last_tick.get(asset, 0.0))
        if not ticks:
            return
        listeners = list(self._watchers.get(asset, ()))
        newest = 0.0
        for raw, price in ticks:
            self._last_tick[asset] = raw
            moment = raw / 1000 if raw > 1e11 else raw  # a time in milliseconds, should one come
            newest = moment
            second = math.floor(moment)
            making = self._making.get(asset)
            if making is None or making[0] < second:
                if making is not None:
                    self._tell(listeners, making[0] + 1, making[1])
                self._making[asset] = (second, price)
            elif making[0] == second:
                self._making[asset] = (second, price)
        self._offsets.append(newest - self._clock.now().timestamp())

    @staticmethod
    def _tell(listeners: list[PriceListener], epoch: int, price: float) -> None:
        for listener in listeners:
            try:
                listener(epoch, price)
            except Exception:
                log.error("quotex_price_listener_failed", exc_info=True)

    # ---- trading -----------------------------------------------------------------------------

    async def place_order(
        self, asset: str, direction: Direction, duration_s: int, amount: Decimal
    ) -> OrderAck:
        validate_order(direction, duration_s, amount)
        client = self._require_client()
        if client.active_account_is_demo() != (self._account_type is AccountType.DEMO):
            raise AccountMismatchError(
                f"adapter is set to {self._account_type.value} but the connection is on the other "
                "account; order not sent"
            )
        if not self.is_open(asset):
            raise AssetClosedError(f"{asset} is unknown or closed; order not sent")
        await self.prepare_asset(asset, duration_s)  # no-op after the first order for this asset

        async with self._order_lock:
            t_sent = self._clock.monotonic_ns()
            order_id = await client.buy(asset, direction, duration_s, amount, self._ack_timeout_s)
            t_acked = self._clock.monotonic_ns()
        return OrderAck(order_id=order_id, t_order_sent_ns=t_sent, t_order_acked_ns=t_acked)

    def set_correction_handler(self, handler: Callable[[TradeResult], None]) -> None:
        """Quotex results are never reported early: nothing to correct."""

    async def await_result(self, order_id: str, timeout_s: float) -> TradeResult:
        client = self._require_client()
        profit = await client.wait_result(order_id, timeout_s)
        return TradeResult(order_id=order_id, outcome=classify_profit(profit), profit=profit)

    # ---- helpers -----------------------------------------------------------------------------

    def _require_client(self) -> QuotexClient:
        client = self._client
        if client is None or self._state is not ConnectionState.CONNECTED:
            raise NotConnectedError(f"not connected to Quotex (state: {self._state.value})")
        return client


async def _close_quietly(client: QuotexClient) -> None:
    try:
        await client.close()
    except Exception:
        log.warning("quotex_client_close_failed", exc_info=True)
