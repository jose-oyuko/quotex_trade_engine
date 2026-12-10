"""Saving and reusing named custom patterns (decision D-93).

A pattern lives on the session that uses it (snapshotted, like the multipliers); these rows are a
shortcut so the owner does not retype "buy, sell, buy, buy" every time.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.clock import Clock
from app.core.errors import DomainError
from app.db.repositories.patterns import PatternRepository
from app.domain.records import StrategyPatternRecord


class PatternError(DomainError):
    """Base class of the errors the pattern service raises."""


class InvalidPatternError(PatternError):
    """The values are well-formed but not acceptable (no name, a pattern that cannot work)."""


class PatternNotFoundError(PatternError):
    pass


class PatternExistsError(PatternError):
    """A pattern with that name is already saved."""


class PatternService:
    def __init__(
        self, session_factory: async_sessionmaker[AsyncSession], clock: Clock, owner: int
    ) -> None:
        self._factory = session_factory
        self._clock = clock
        self._owner = owner

    async def list_all(self) -> list[StrategyPatternRecord]:
        async with self._factory() as session:
            return await PatternRepository(session, self._owner).list_all()

    async def create(self, name: str, pattern: Sequence[bool]) -> StrategyPatternRecord:
        now = self._clock.now()
        record = self._record(None, name, pattern, now, created_at=now)
        try:
            async with self._factory.begin() as session:
                return await PatternRepository(session, self._owner).add(record)
        except IntegrityError as exc:
            raise PatternExistsError(f"a pattern named {name.strip()!r} is already saved") from exc

    async def update(
        self, pattern_id: int, name: str, pattern: Sequence[bool]
    ) -> StrategyPatternRecord:
        now = self._clock.now()
        async with self._factory.begin() as session:
            repo = PatternRepository(session, self._owner)
            existing = await repo.get(pattern_id)
            if existing is None:
                raise PatternNotFoundError(f"no pattern {pattern_id}")
            record = self._record(pattern_id, name, pattern, now, created_at=existing.created_at)
            try:
                await repo.update(record)
            except IntegrityError as exc:
                raise PatternExistsError(
                    f"a pattern named {name.strip()!r} is already saved"
                ) from exc
        return record

    async def delete(self, pattern_id: int) -> None:
        async with self._factory.begin() as session:
            repo = PatternRepository(session, self._owner)
            if not await repo.delete(pattern_id):
                raise PatternNotFoundError(f"no pattern {pattern_id}")

    @staticmethod
    def _record(
        pattern_id: int | None,
        name: str,
        pattern: Sequence[bool],
        now: datetime,
        *,
        created_at: datetime,
    ) -> StrategyPatternRecord:
        try:
            return StrategyPatternRecord(
                id=pattern_id,
                name=name.strip(),
                pattern=tuple(bool(flag) for flag in pattern),
                created_at=created_at,
                updated_at=now,
            )
        except ValueError as exc:
            raise InvalidPatternError(str(exc)) from exc
