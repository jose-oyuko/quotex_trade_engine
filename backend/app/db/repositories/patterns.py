from __future__ import annotations

from dataclasses import replace

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import StrategyPattern
from app.db.repositories._mapping import to_record, to_values
from app.domain.records import StrategyPatternRecord


class PatternRepository:
    """One person's saved custom patterns. Someone else's is never found here."""

    def __init__(self, session: AsyncSession, owner: int) -> None:
        self._session = session
        self._owner = owner

    async def list_all(self) -> list[StrategyPatternRecord]:
        rows = await self._session.scalars(
            select(StrategyPattern)
            .where(StrategyPattern.user_id == self._owner)
            .order_by(StrategyPattern.name)
        )
        return [to_record(StrategyPatternRecord, row) for row in rows]

    async def get(self, pattern_id: int) -> StrategyPatternRecord | None:
        row = await self._session.scalar(
            select(StrategyPattern).where(
                StrategyPattern.id == pattern_id, StrategyPattern.user_id == self._owner
            )
        )
        return to_record(StrategyPatternRecord, row) if row else None

    async def add(self, record: StrategyPatternRecord) -> StrategyPatternRecord:
        row = StrategyPattern(
            user_id=self._owner, **{k: v for k, v in to_values(record).items() if k != "id"}
        )
        self._session.add(row)
        await self._session.flush()
        return replace(record, id=row.id)

    async def update(self, record: StrategyPatternRecord) -> None:
        row = await self._session.scalar(
            select(StrategyPattern).where(
                StrategyPattern.id == record.id, StrategyPattern.user_id == self._owner
            )
        )
        if row is None:
            raise LookupError(f"pattern {record.id} not found")
        row.name = record.name
        row.pattern = record.pattern
        row.updated_at = record.updated_at
        await self._session.flush()

    async def delete(self, pattern_id: int) -> bool:
        result = await self._session.execute(
            delete(StrategyPattern).where(
                StrategyPattern.id == pattern_id, StrategyPattern.user_id == self._owner
            )
        )
        await self._session.flush()
        return result.rowcount > 0  # type: ignore[attr-defined, no-any-return]
