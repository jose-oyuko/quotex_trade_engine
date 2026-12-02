from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Chain
from app.db.repositories._mapping import OwnershipError, page, to_record, to_values
from app.domain.enums import ACTIVE_CHAIN_STATUSES, AccountType, Broker, ChainStatus
from app.domain.records import ChainRecord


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

    def _filtered[S: Select[Any]](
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
