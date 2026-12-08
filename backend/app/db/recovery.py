"""Startup recovery: what was still in flight when the application last stopped."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.repositories import (
    ChainRepository,
    GroupRepository,
    SessionRepository,
    TradeRepository,
    UserSettingsRepository,
)
from app.domain.enums import Broker
from app.domain.records import (
    AppSettingRecord,
    ChainRecord,
    GroupRecord,
    GroupSettingsRecord,
    SessionRecord,
    SessionRunRecord,
    SimulationRecord,
    TradeRecord,
)

# How far back settled trades are read: enough to cover any "day" the risk limits can define.
RECENT_TRADES_WINDOW = timedelta(hours=48)
# How far back trades left `unknown` are looked up on a broker that keeps every contract (D-78).
UNKNOWN_LOOKUP_WINDOW = timedelta(days=7)


@dataclass(slots=True, frozen=True)
class RecoveryState:
    """Everything the engine needs to rebuild its in-memory state after a restart."""

    groups: list[GroupRecord]
    group_settings: list[GroupSettingsRecord]
    open_chains: list[ChainRecord]
    unsettled_trades: list[TradeRecord]
    app_settings: list[AppSettingRecord] = field(default_factory=list)
    recent_settled_trades: list[TradeRecord] = field(default_factory=list)
    sessions: list[SessionRecord] = field(default_factory=list)
    unfinished_runs: list[SessionRunRecord] = field(default_factory=list)
    unknown_trades: list[TradeRecord] = field(default_factory=list)  # Deriv only, recent
    unfinished_simulations: list[SimulationRecord] = field(default_factory=list)


async def load_recovery_state(
    session_factory: async_sessionmaker[AsyncSession], owner: int, *, now: datetime | None = None
) -> RecoveryState:
    """One short read transaction, for one person's engine (decision D-87). The engine decides what
    to do with the result: settle trades past their expiry from Quotex history, or mark them
    `unknown`."""
    moment = now or datetime.now(UTC)
    since = moment - RECENT_TRADES_WINDOW
    async with session_factory() as session:
        groups = GroupRepository(session, owner)
        trades = TradeRepository(session, owner)
        sessions = SessionRepository(session, owner)
        return RecoveryState(
            groups=await groups.list_all(),
            group_settings=await groups.list_settings(),
            open_chains=await ChainRepository(session, owner).list_open(),
            unsettled_trades=await trades.list_unsettled(),
            app_settings=await UserSettingsRepository(session, owner).all(),
            recent_settled_trades=await trades.list_settled_since(since),
            sessions=await sessions.list_all(),
            unfinished_runs=await sessions.list_unfinished_runs(),
            unfinished_simulations=await sessions.list_unfinished_simulations(),
            unknown_trades=await trades.list_unknown_since(
                moment - UNKNOWN_LOOKUP_WINDOW, Broker.DERIV
            ),
        )
