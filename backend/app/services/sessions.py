"""Creating, editing and deleting trading sessions, and telling the running engine about it.

A session is saved with a hidden group of its own (decision D-71): the group carries the strategy
settings, so chains, trades, reports and limits work as they do for a Telegram group. The database
is written first; only when that has been committed is the engine told.

A session that is running cannot be edited or deleted: stop it first, so a run never changes under
the owner's feet. A session with runs on record cannot be deleted either (its history would lose
its owner): disable it instead.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import datetime, time, timedelta
from decimal import Decimal
from uuid import UUID

import structlog
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.brokers.base import ConnectionState
from app.core.clock import Clock
from app.core.errors import DomainError
from app.db.repositories import GroupRepository, SessionRepository
from app.domain.enums import (
    AssetSuffixMode,
    Broker,
    GroupSource,
    OpenRule,
    RepeatKind,
    SessionMode,
    Strategy,
)
from app.domain.records import (
    GroupRecord,
    GroupSettingsRecord,
    SessionRecord,
    SessionRunRecord,
    SimulationRecord,
    SimulationSpec,
    SimulationTradeRecord,
)
from app.engine.engine import Engine
from app.engine.strategies import max_steps_of
from app.market.detector import MarketRules
from app.services.simulation_history import SimulationEntry, entry_of
from app.sessions.schedule import (
    SEARCH_DAYS,
    TRADE_LENGTHS_S,
    Window,
    is_on_boundary,
    next_window,
    windows_between,
)
from app.signals.timezones import InvalidTimezoneError, parse_timezone

log = structlog.get_logger()

_ASSET = re.compile(r"^[A-Z0-9]{3,12}(_otc)?$")
# Deriv: a forex pair (`EURUSD`) or a synthetic index as Deriv names it (`R_75`, `1HZ100V`)
_DERIV_ASSET = re.compile(r"^[A-Za-z0-9_]{2,20}$")
SESSION_PARSER = "session"  # the hidden group has no parser: this only fills the column
# A trend session reads the last 100 candles before it starts: longer candles would be days of ticks
MAX_TREND_CANDLE_S = 900
MAX_SIMULATIONS = 5


class SessionError(DomainError):
    """Base class of the errors the session service raises."""


class InvalidSessionError(SessionError):
    """The values are well-formed but not acceptable (an unknown trade length, a bad zone...)."""


class SessionNotFoundError(SessionError):
    pass


class SimulationNotFoundError(SessionNotFoundError):
    pass


class SessionInUseError(SessionError):
    """The session is running, or has runs on record, so it cannot be edited or deleted."""


@dataclass(slots=True, frozen=True)
class SessionValues:
    """What the owner chooses for a session."""

    name: str
    enabled: bool
    asset: str
    duration_s: int
    start_time: time
    end_time: time
    timezone: str
    repeat: RepeatKind
    weekdays: tuple[int, ...]
    pause_s: int
    profit_target: Decimal | None
    loss_limit: Decimal | None
    max_pairs: int | None
    # the strategy part
    strategy: Strategy
    base_stake: Decimal
    max_steps: int
    multipliers: tuple[Decimal, ...]
    min_payout_pct: int
    # Strategy.CUSTOM only (decision D-93): one flag per trade, True = opposite to the first.
    custom_pattern: tuple[bool, ...] | None = None
    # how pairs are spaced (decision D-73)
    mode: SessionMode = SessionMode.SEQUENTIAL
    max_open_pairs: int = 1
    broker: Broker = Broker.QUOTEX  # decision D-75
    opens: OpenRule = OpenRule.WINDOW  # decision D-90
    market: MarketRules = field(default_factory=MarketRules)
    trend_max_candles: int | None = 20
    simulations: tuple[SimulationSpec, ...] = ()  # decision D-92


@dataclass(slots=True, frozen=True)
class SessionView:
    session: SessionRecord
    settings: GroupSettingsRecord | None
    next_window: Window | None  # the next time it will start by itself (None: finished or off)
    warnings: tuple[str, ...] = ()


type EngineProvider = Callable[[], Engine | None]


class SessionService:
    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        clock: Clock,
        engine: EngineProvider,
        owner: int,
    ) -> None:
        self._factory = session_factory
        self._clock = clock
        self._engine = engine
        self._owner = owner

    # --- reading ---

    async def list_all(self) -> list[SessionView]:
        async with self._factory() as session:
            groups = GroupRepository(session, self._owner)
            settings = {s.group_id: s for s in await groups.list_settings()}
            records = await SessionRepository(session, self._owner).list_all()
        return [self._view(r, settings.get(r.group_id)) for r in records]

    async def get(self, session_id: int) -> SessionView:
        async with self._factory() as session:
            record = await SessionRepository(session, self._owner).get(session_id)
            if record is None:
                raise SessionNotFoundError(f"no session {session_id}")
            settings = await GroupRepository(session, self._owner).get_settings(record.group_id)
        return self._view(record, settings)

    async def runs(
        self, *, session_id: int | None = None, limit: int = 50, offset: int = 0
    ) -> list[SessionRunRecord]:
        async with self._factory() as session:
            if (
                session_id is not None
                and await SessionRepository(session, self._owner).get(session_id) is None
            ):
                raise SessionNotFoundError(f"no session {session_id}")
            return await SessionRepository(session, self._owner).list_runs(
                session_id=session_id, limit=limit, offset=offset
            )

    async def count_runs(self, *, session_id: int | None = None) -> int:
        async with self._factory() as session:
            return await SessionRepository(session, self._owner).count_runs(session_id=session_id)

    async def simulations_of(self, runs: list[SessionRunRecord]) -> list[SimulationRecord]:
        async with self._factory() as session:
            repo = SessionRepository(session, self._owner)
            return await repo.simulations_of_runs([r.id for r in runs])

    async def simulation_history(
        self, simulation_id: UUID, *, limit: int, offset: int
    ) -> tuple[list[SimulationEntry], int]:
        """The pairs a simulation opened, newest first, each with its sides and their trades."""
        async with self._factory() as session:
            repo = SessionRepository(session, self._owner)
            simulation = await repo.get_simulation(simulation_id)
            if simulation is None:
                raise SimulationNotFoundError("no such simulation")
            numbers = await repo.list_simulation_pairs(simulation_id, limit=limit, offset=offset)
            found = await repo.simulation_trades_of_pairs(simulation_id, numbers)
            by_pair: dict[int, list[SimulationTradeRecord]] = {n: [] for n in numbers}
            for trade in found:
                by_pair[trade.pair_no].append(trade)
            entries = [entry_of(n, by_pair[n], simulation) for n in numbers]
            return entries, await repo.count_simulation_pairs(simulation_id)

    # --- writing ---

    async def create(self, values: SessionValues) -> SessionView:
        now = self._clock.now()
        async with self._factory.begin() as session:
            record = self._record(None, 0, values, now, once_after=now, created_at=now)
            groups = GroupRepository(session, self._owner)
            group = await groups.add(
                GroupRecord(
                    telegram_chat_id=None,
                    title=f"Session: {values.name.strip()}"[:255],
                    enabled=True,
                    created_at=now,
                    updated_at=now,
                    source=GroupSource.SESSION,
                    broker=values.broker,
                )
            )
            if group.id is None:
                raise RuntimeError("the database did not assign a group id")
            settings = self._settings(group.id, values, now)
            await groups.save_settings(settings)
            stored = await SessionRepository(session, self._owner).add(
                replace(record, group_id=group.id)
            )
        self._tell_engine(group, stored, settings)
        return self._view(stored, settings)

    async def update(self, session_id: int, values: SessionValues) -> SessionView:
        now = self._clock.now()
        self._refuse_while_running(session_id)
        async with self._factory.begin() as session:
            repo = SessionRepository(session, self._owner)
            existing = await repo.get(session_id)
            if existing is None:
                raise SessionNotFoundError(f"no session {session_id}")
            # saving a ONCE session arms it again: it runs at its next start time
            record = self._record(
                session_id,
                existing.group_id,
                values,
                now,
                once_after=now,
                created_at=existing.created_at,
            )
            groups = GroupRepository(session, self._owner)
            group = await groups.get(existing.group_id)
            if group is None:
                raise RuntimeError("the session's hidden group is missing")
            group = replace(
                group,
                title=f"Session: {values.name.strip()}"[:255],
                broker=values.broker,
                updated_at=now,
            )
            settings = self._settings(existing.group_id, values, now)
            await groups.update(group)
            await groups.save_settings(settings)
            await repo.update(record)
        self._tell_engine(group, record, settings)
        return self._view(record, settings)

    async def delete(self, session_id: int) -> None:
        self._refuse_while_running(session_id)
        try:
            async with self._factory.begin() as session:
                repo = SessionRepository(session, self._owner)
                existing = await repo.get(session_id)
                if existing is None:
                    raise SessionNotFoundError(f"no session {session_id}")
                if await repo.has_runs(session_id):
                    raise SessionInUseError(
                        "the session has runs on record and cannot be deleted: disable it instead"
                    )
                await repo.delete(session_id)
                groups = GroupRepository(session, self._owner)
                await groups.delete(existing.group_id)
        except IntegrityError as exc:
            raise SessionInUseError(
                "the session has trades or signals on record and cannot be deleted: "
                "disable it instead"
            ) from exc
        engine = self._engine()
        if engine is not None:
            engine.remove_session(session_id)

    # --- internals ---

    def _refuse_while_running(self, session_id: int) -> None:
        engine = self._engine()
        if engine is not None and engine.scheduler.active_run_of(session_id) is not None:
            raise SessionInUseError(
                "the session is running: stop it (and let its chains finish) first"
            )

    def _view(self, record: SessionRecord, settings: GroupSettingsRecord | None) -> SessionView:
        now = self._clock.now()
        upcoming = next_window(record, now) if record.enabled else None
        warnings: list[str] = []
        if not _starts_on_a_candle(record, now):
            warnings.append(
                f"The start time is not on a {record.duration_s // 60}-minute candle boundary: "
                "the first trades start mid-candle, and Quotex may give them a different expiry "
                "than the trade length."
            )
        if record.profit_target is None and record.loss_limit is None:
            warnings.append(
                "No profit target and no loss limit: the session only stops at the end of its "
                "window."
            )
        return SessionView(record, settings, upcoming, tuple(warnings))

    def _record(
        self,
        session_id: int | None,
        group_id: int,
        values: SessionValues,
        now: datetime,
        *,
        once_after: datetime,
        created_at: datetime,
    ) -> SessionRecord:
        self._check_asset(values)
        if values.duration_s not in TRADE_LENGTHS_S:
            allowed = ", ".join(f"{s // 60} min" for s in TRADE_LENGTHS_S)
            raise InvalidSessionError(f"the trade length must be one of: {allowed}")
        self._check_offered(values)
        if values.opens is OpenRule.BREAKOUT:
            self._check_trend(values)
        self._check_simulations(values)
        try:
            parse_timezone(values.timezone)
            return SessionRecord(
                id=session_id,
                name=values.name.strip(),
                enabled=values.enabled,
                group_id=group_id,
                asset=values.asset,
                duration_s=values.duration_s,
                start_time=values.start_time,
                end_time=values.end_time,
                timezone=values.timezone,
                repeat=values.repeat,
                weekdays=tuple(sorted(set(values.weekdays))),
                pause_s=values.pause_s,
                profit_target=values.profit_target,
                loss_limit=values.loss_limit,
                max_pairs=values.max_pairs,
                mode=values.mode,
                max_open_pairs=values.max_open_pairs,
                broker=values.broker,
                opens=values.opens,
                market=values.market,
                trend_max_candles=values.trend_max_candles,
                simulations=values.simulations,
                once_after=once_after,
                created_at=created_at,
                updated_at=now,
            )
        except (InvalidTimezoneError, ValueError) as exc:
            raise InvalidSessionError(str(exc)) from exc

    @staticmethod
    def _check_trend(values: SessionValues) -> None:
        if values.broker is not Broker.DERIV:
            raise InvalidSessionError(
                "Trading after a breakout needs live and past prices, which only Deriv gives: "
                "choose Deriv, or open pairs all through the window."
            )
        if values.duration_s > MAX_TREND_CANDLE_S:
            raise InvalidSessionError(
                "Trading after a breakout works with trade lengths up to "
                f"{MAX_TREND_CANDLE_S // 60} minutes."
            )

    def _check_simulations(self, values: SessionValues) -> None:
        if not values.simulations:
            return
        if len(values.simulations) > MAX_SIMULATIONS:
            raise InvalidSessionError(f"at most {MAX_SIMULATIONS} simulations per session")
        for number, spec in enumerate(values.simulations, start=1):
            limit = max_steps_of(spec.strategy)
            if limit is not None and spec.max_steps > limit:
                raise InvalidSessionError(
                    f"simulation {number}: growing flip has at most {limit} steps"
                )
            if spec.opens is OpenRule.BREAKOUT and values.duration_s > MAX_TREND_CANDLE_S:
                raise InvalidSessionError(
                    f"simulation {number}: trading after a breakout works with trade lengths up "
                    f"to {MAX_TREND_CANDLE_S // 60} minutes."
                )

    @staticmethod
    def _check_asset(values: SessionValues) -> None:
        if values.broker is Broker.DERIV:
            if values.asset.lower().endswith("_otc"):
                raise InvalidSessionError(
                    f"{values.asset!r} is an OTC pair: Deriv has none. Use the pair itself "
                    "(EURUSD, 15 minutes or more) or a synthetic index (R_75, 1 minute or more)"
                )
            if not _DERIV_ASSET.match(values.asset):
                raise InvalidSessionError(
                    f"{values.asset!r} is not a Deriv asset name: use a pair like EURUSD or an "
                    "index as Deriv names it, like R_75 or 1HZ100V"
                )
            return
        if not _ASSET.match(values.asset):
            raise InvalidSessionError(
                f"{values.asset!r} is not a Quotex asset name: use letters and digits, "
                "like EURUSD or EURUSD_otc"
            )

    def _check_offered(self, values: SessionValues) -> None:
        """Refuse an asset or trade length the broker does not offer, when the running engine
        knows it (Deriv's trade lengths come from the asset). Without that knowledge the session
        is saved, and a round that cannot trade is skipped with the reason."""
        engine = self._engine()
        adapter = None if engine is None else engine.executor.adapter(values.broker)
        if adapter is None or adapter.state is not ConnectionState.CONNECTED:
            return
        refused = adapter.order_refusal(values.asset, values.duration_s)
        if refused is not None:
            raise InvalidSessionError(refused)

    def _settings(self, group_id: int, values: SessionValues, now: datetime) -> GroupSettingsRecord:
        try:
            return GroupSettingsRecord(
                group_id=group_id,
                parser=SESSION_PARSER,
                asset_suffix_mode=AssetSuffixMode.NONE,
                timezone="UTC",
                strategy=values.strategy,
                base_stake=values.base_stake,
                max_steps=values.max_steps,
                multipliers=values.multipliers,
                min_payout_pct=values.min_payout_pct,
                custom_pattern=values.custom_pattern,
                updated_at=now,
            )
        except ValueError as exc:
            raise InvalidSessionError(str(exc)) from exc

    def _tell_engine(
        self, group: GroupRecord, session: SessionRecord, settings: GroupSettingsRecord
    ) -> None:
        engine = self._engine()
        if engine is not None:
            engine.set_group(group, settings)
            engine.set_session(session, settings)


def _starts_on_a_candle(record: SessionRecord, now: datetime) -> bool:
    """True if the next few windows start on a candle boundary of the trade length (candles are
    counted from 00:00 UTC)."""
    windows = list(windows_between(record, now, now + timedelta(days=SEARCH_DAYS)))[:3]
    return all(is_on_boundary(w.start, record.duration_s) for w in windows)
