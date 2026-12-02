from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Signal
from app.db.repositories._mapping import OwnershipError, page, to_record, to_values
from app.domain.enums import SignalStatus
from app.domain.records import SignalRecord


class SignalRepository:
    """One person's signal inbox. Rows are never deleted: the inbox is the audit trail."""

    def __init__(self, session: AsyncSession, owner: int) -> None:
        self._session = session
        self._owner = owner

    async def upsert(self, signal: SignalRecord) -> None:
        existing = await self._session.get(Signal, signal.id)
        if existing is not None and existing.user_id != self._owner:
            raise OwnershipError(f"signal {signal.id} belongs to someone else")
        await self._session.merge(Signal(user_id=self._owner, **to_values(signal)))
        await self._session.flush()

    async def get(self, signal_id: UUID) -> SignalRecord | None:
        row = await self._session.scalar(
            select(Signal).where(Signal.id == signal_id, Signal.user_id == self._owner)
        )
        return to_record(SignalRecord, row) if row else None

    async def list(
        self,
        *,
        group_id: int | None = None,
        status: SignalStatus | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[SignalRecord]:
        """Newest first."""
        limit, offset = page(limit, offset)
        stmt = self._filtered(select(Signal), group_id, status)
        stmt = stmt.order_by(Signal.received_at.desc(), Signal.id).limit(limit).offset(offset)
        return [to_record(SignalRecord, row) for row in await self._session.scalars(stmt)]

    async def count(
        self, *, group_id: int | None = None, status: SignalStatus | None = None
    ) -> int:
        stmt = self._filtered(select(func.count()).select_from(Signal), group_id, status)
        return await self._session.scalar(stmt) or 0

    def _filtered[S: Select[Any]](
        self, stmt: S, group_id: int | None, status: SignalStatus | None
    ) -> S:
        stmt = stmt.where(Signal.user_id == self._owner)
        if group_id is not None:
            stmt = stmt.where(Signal.group_id == group_id)
        if status is not None:
            stmt = stmt.where(Signal.status == status)
        return stmt
