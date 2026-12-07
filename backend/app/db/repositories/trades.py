from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Chain, Trade
from app.db.repositories._mapping import OwnershipError, page, to_record, to_values
from app.domain.enums import (
    RESULT_TRADE_STATUSES,
    UNSETTLED_TRADE_STATUSES,
    AccountType,
    Broker,
    TradeStatus,
)
from app.domain.records import TradeRecord


class TradeRepository:
    """One person's trades. Trades are never deleted: they are the financial record."""

    def __init__(self, session: AsyncSession, owner: int) -> None:
        self._session = session
        self._owner = owner

    async def upsert(self, trade: TradeRecord) -> None:
        existing = await self._session.get(Trade, trade.id)
        if existing is not None and existing.user_id != self._owner:
            raise OwnershipError(f"trade {trade.id} belongs to someone else")
        await self._session.merge(Trade(user_id=self._owner, **to_values(trade)))
        await self._session.flush()

    async def get(self, trade_id: UUID) -> TradeRecord | None:
        row = await self._session.scalar(
            select(Trade).where(Trade.id == trade_id, Trade.user_id == self._owner)
        )
        return to_record(TradeRecord, row) if row else None

    async def list_for_chain(self, chain_id: UUID) -> list[TradeRecord]:
        stmt = (
            select(Trade)
            .where(Trade.chain_id == chain_id, Trade.user_id == self._owner)
            .order_by(Trade.step)
        )
        return [to_record(TradeRecord, row) for row in await self._session.scalars(stmt)]

    async def list_for_chains(self, chain_ids: Sequence[UUID]) -> dict[UUID, list[TradeRecord]]:
        """The trades of several chains, each chain's in step order."""
        stmt = (
            select(Trade)
            .where(Trade.user_id == self._owner, Trade.chain_id.in_(chain_ids))
            .order_by(Trade.step, Trade.created_at)
        )
        found: dict[UUID, list[TradeRecord]] = {}
        for row in await self._session.scalars(stmt):
            found.setdefault(row.chain_id, []).append(to_record(TradeRecord, row))
        return found

    async def money_by_chain(
        self,
        *,
        group_id: int | None = None,
        account_type: AccountType | None = None,
        broker: Broker | None = None,
    ) -> dict[UUID, tuple[Decimal, int]]:
        """Per chain that a signal started: its profit so far, and how many of its trades have a
        result."""
        stmt = self._filtered(
            select(Trade.chain_id, func.sum(Trade.profit), func.count(Trade.profit)),
            group_id,
            account_type,
            None,
            broker,
        )
        stmt = stmt.join(Chain, Chain.id == Trade.chain_id).where(Chain.session_run_id.is_(None))
        stmt = stmt.group_by(Trade.chain_id)
        return {
            chain_id: (profit if profit is not None else Decimal("0.00"), results)
            for chain_id, profit, results in await self._session.execute(stmt)
        }

    async def list_unsettled(self) -> list[TradeRecord]:
        """Trades whose result is not known yet (pending or open); checked after a restart."""
        stmt = (
            select(Trade)
            .where(Trade.user_id == self._owner, Trade.status.in_(UNSETTLED_TRADE_STATUSES))
            .order_by(Trade.created_at)
        )
        return [to_record(TradeRecord, row) for row in await self._session.scalars(stmt)]

    async def list_unknown_since(self, since: datetime, broker: Broker) -> list[TradeRecord]:
        """Trades on `broker` whose result was never learned (`unknown`) and that have a broker
        order id, created at or after `since`: a restart asks the broker for them (D-78)."""
        stmt = (
            select(Trade)
            .where(
                Trade.user_id == self._owner,
                Trade.status == TradeStatus.UNKNOWN,
                Trade.broker == broker,
                Trade.broker_order_id.is_not(None),
                Trade.created_at >= since,
            )
            .order_by(Trade.created_at)
        )
        return [to_record(TradeRecord, row) for row in await self._session.scalars(stmt)]

    async def list_settled_since(self, since: datetime) -> list[TradeRecord]:
        """Trades with a known result settled at or after `since` (rebuilds the daily totals)."""
        stmt = (
            select(Trade)
            .where(
                Trade.user_id == self._owner,
                Trade.settled_at >= since,
                Trade.status.in_(RESULT_TRADE_STATUSES),
            )
            .order_by(Trade.settled_at)
        )
        return [to_record(TradeRecord, row) for row in await self._session.scalars(stmt)]

    async def list(
        self,
        *,
        group_id: int | None = None,
        account_type: AccountType | None = None,
        broker: Broker | None = None,
        status: TradeStatus | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[TradeRecord]:
        """Newest first."""
        limit, offset = page(limit, offset)
        stmt = self._filtered(select(Trade), group_id, account_type, status, broker)
        stmt = stmt.order_by(Trade.created_at.desc(), Trade.id).limit(limit).offset(offset)
        return [to_record(TradeRecord, row) for row in await self._session.scalars(stmt)]

    async def count(
        self,
        *,
        group_id: int | None = None,
        account_type: AccountType | None = None,
        broker: Broker | None = None,
        status: TradeStatus | None = None,
    ) -> int:
        stmt = self._filtered(
            select(func.count()).select_from(Trade), group_id, account_type, status, broker
        )
        return await self._session.scalar(stmt) or 0

    def _filtered[S: Select[*tuple[Any, ...]]](
        self,
        stmt: S,
        group_id: int | None,
        account_type: AccountType | None,
        status: TradeStatus | None,
        broker: Broker | None = None,
    ) -> S:
        stmt = stmt.where(Trade.user_id == self._owner)
        if broker is not None:
            stmt = stmt.where(Trade.broker == broker)
        if group_id is not None:
            stmt = stmt.where(Trade.group_id == group_id)
        if account_type is not None:
            stmt = stmt.where(Trade.account_type == account_type)
        if status is not None:
            stmt = stmt.where(Trade.status == status)
        return stmt
