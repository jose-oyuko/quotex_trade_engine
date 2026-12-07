from __future__ import annotations

from collections.abc import Sequence
from dataclasses import fields
from typing import Any
from uuid import UUID

from sqlalchemy import (
    Integer,
    Select,
    and_,
    case,
    false,
    func,
    or_,
    select,
    type_coerce,
)
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Chain, Trade
from app.db.repositories._mapping import OwnershipError, page, to_record, to_values
from app.domain.enums import (
    ACTIVE_CHAIN_STATUSES,
    AccountType,
    Broker,
    ChainStatus,
    HistoryOutcome,
)
from app.domain.records import ChainHead, ChainRecord, SessionPair


class ChainRepository:
    """One person's chains."""

    def __init__(self, session: AsyncSession, owner: int) -> None:
        self._session = session
        self._owner = owner

    async def upsert(self, chain: ChainRecord) -> None:
        existing = await self._session.get(Chain, chain.id)
        if existing is not None and existing.user_id != self._owner:
            raise OwnershipError(f"chain {chain.id} belongs to someone else")
        await self._session.merge(Chain(user_id=self._owner, **to_values(chain)))
        await self._session.flush()

    async def get(self, chain_id: UUID) -> ChainRecord | None:
        row = await self._session.scalar(
            select(Chain).where(Chain.id == chain_id, Chain.user_id == self._owner)
        )
        return to_record(ChainRecord, row) if row else None

    async def list_open(self) -> list[ChainRecord]:
        """Chains that still need the engine after a restart (pending or open)."""
        stmt = (
            select(Chain)
            .where(Chain.user_id == self._owner, Chain.status.in_(ACTIVE_CHAIN_STATUSES))
            .order_by(Chain.created_at)
        )
        return [to_record(ChainRecord, row) for row in await self._session.scalars(stmt)]

    async def signal_heads(
        self,
        *,
        group_id: int | None = None,
        account_type: AccountType | None = None,
        broker: Broker | None = None,
    ) -> list[ChainHead]:
        """Every matching chain that a signal started (not a session's), small, oldest first."""
        columns = [getattr(Chain, f.name) for f in fields(ChainHead)]
        stmt = self._filtered(select(*columns), group_id, None, account_type, broker)
        stmt = stmt.where(Chain.session_run_id.is_(None)).order_by(Chain.created_at, Chain.id)
        return [ChainHead(*row) for row in await self._session.execute(stmt)]

    async def session_pairs(
        self,
        *,
        group_id: int | None = None,
        account_type: AccountType | None = None,
        broker: Broker | None = None,
        outcome: HistoryOutcome | None = None,
        limit: int,
    ) -> tuple[list[SessionPair], int]:
        """The `limit` newest matching session pairs, and how many match. The database does the
        grouping: this runs beside the engine, so Python must not walk the whole history."""
        stmt = self._filtered(
            select(Chain.session_run_id, Chain.pair_no, func.min(Chain.created_at)),
            group_id,
            None,
            account_type,
            broker,
        )
        stmt = stmt.where(Chain.session_run_id.is_not(None))
        stmt = stmt.group_by(Chain.session_run_id, Chain.pair_no)
        if outcome is not None:
            stmt = self._having(stmt, outcome)
        total = await self._session.scalar(select(func.count()).select_from(stmt.subquery()))
        newest = stmt.order_by(
            func.min(Chain.created_at).desc(), Chain.session_run_id, Chain.pair_no
        ).limit(limit)
        pairs = [
            SessionPair(run_id, pair_no, started)
            for run_id, pair_no, started in await self._session.execute(newest)
            if run_id is not None and pair_no is not None  # a session's chain has both
        ]
        return pairs, total or 0

    async def of_pairs(self, pairs: Sequence[SessionPair]) -> list[ChainRecord]:
        """The chains of these pairs, oldest first."""
        wanted = [and_(Chain.session_run_id == p.run_id, Chain.pair_no == p.pair_no) for p in pairs]
        stmt = (
            select(Chain)
            .where(Chain.user_id == self._owner, or_(false(), *wanted))
            .order_by(Chain.created_at, Chain.id)
        )
        return [to_record(ChainRecord, row) for row in await self._session.scalars(stmt)]

    def _having[S: Select[*tuple[Any, ...]]](self, stmt: S, outcome: HistoryOutcome) -> S:
        """Keep the grouped pairs that ended this way: the rules of
        `app.services.history.outcome_of`, written for the database."""
        money = (
            select(
                Trade.chain_id,
                func.sum(Trade.profit).label("profit"),
                func.count(Trade.profit).label("results"),
            )
            .where(Trade.user_id == self._owner)
            .group_by(Trade.chain_id)
            .subquery()
        )
        stmt = stmt.outerjoin(money, money.c.chain_id == Chain.id)
        running = func.sum(case((Chain.status.in_(ACTIVE_CHAIN_STATUSES), 1), else_=0))
        unknown = func.sum(case((Chain.status == ChainStatus.UNKNOWN, 1), else_=0))
        results = func.sum(func.coalesce(money.c.results, 0))
        # money is stored as whole cents (decision D-22), so the database compares integers
        profit = type_coerce(func.sum(money.c.profit), Integer)
        if outcome is HistoryOutcome.RUNNING:
            return stmt.having(running > 0)
        if outcome is HistoryOutcome.UNKNOWN:
            return stmt.having(running == 0, unknown > 0)
        if outcome is HistoryOutcome.NOT_PLACED:
            return stmt.having(running == 0, unknown == 0, results == 0)
        signed = {
            HistoryOutcome.PROFIT: profit > 0,
            HistoryOutcome.LOSS: profit < 0,
            HistoryOutcome.EVEN: profit == 0,
        }[outcome]
        return stmt.having(running == 0, unknown == 0, results > 0, signed)

    async def get_many(self, chain_ids: Sequence[UUID]) -> dict[UUID, ChainRecord]:
        stmt = select(Chain).where(Chain.user_id == self._owner, Chain.id.in_(chain_ids))
        return {row.id: to_record(ChainRecord, row) for row in await self._session.scalars(stmt)}

    async def list(
        self,
        *,
        group_id: int | None = None,
        status: ChainStatus | None = None,
        account_type: AccountType | None = None,
        broker: Broker | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ChainRecord]:
        """Newest first."""
        limit, offset = page(limit, offset)
        stmt = self._filtered(select(Chain), group_id, status, account_type, broker)
        stmt = stmt.order_by(Chain.created_at.desc(), Chain.id).limit(limit).offset(offset)
        return [to_record(ChainRecord, row) for row in await self._session.scalars(stmt)]

    async def count(
        self,
        *,
        group_id: int | None = None,
        status: ChainStatus | None = None,
        account_type: AccountType | None = None,
        broker: Broker | None = None,
    ) -> int:
        stmt = self._filtered(
            select(func.count()).select_from(Chain), group_id, status, account_type, broker
        )
        return await self._session.scalar(stmt) or 0

    def _filtered[S: Select[*tuple[Any, ...]]](
        self,
        stmt: S,
        group_id: int | None,
        status: ChainStatus | None,
        account_type: AccountType | None,
        broker: Broker | None = None,
    ) -> S:
        stmt = stmt.where(Chain.user_id == self._owner)
        if broker is not None:
            stmt = stmt.where(Chain.broker == broker)
        if group_id is not None:
            stmt = stmt.where(Chain.group_id == group_id)
        if status is not None:
            stmt = stmt.where(Chain.status == status)
        if account_type is not None:
            stmt = stmt.where(Chain.account_type == account_type)
        return stmt
