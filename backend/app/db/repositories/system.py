"""Risk events, balance snapshots and settings."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import AppSetting, BalanceSnapshot, RiskEvent, UserSetting
from app.db.repositories._mapping import OwnershipError, page, to_record, to_values
from app.domain.enums import AccountType
from app.domain.records import (
    AppSettingRecord,
    BalanceSnapshotRecord,
    JsonScalar,
    RiskEventRecord,
)


class RiskEventRepository:
    """One person's risk events."""

    def __init__(self, session: AsyncSession, owner: int) -> None:
        self._session = session
        self._owner = owner

    async def add(self, event: RiskEventRecord) -> None:
        existing = await self._session.get(RiskEvent, event.id)
        if existing is not None and existing.user_id != self._owner:
            raise OwnershipError(f"risk event {event.id} belongs to someone else")
        await self._session.merge(RiskEvent(user_id=self._owner, **to_values(event)))
        await self._session.flush()

    async def count(self) -> int:
        stmt = select(func.count()).select_from(RiskEvent).where(RiskEvent.user_id == self._owner)
        return await self._session.scalar(stmt) or 0

    async def list_recent(self, *, limit: int = 100, offset: int = 0) -> list[RiskEventRecord]:
        limit, offset = page(limit, offset)
        stmt = (
            select(RiskEvent)
            .where(RiskEvent.user_id == self._owner)
            .order_by(RiskEvent.occurred_at.desc(), RiskEvent.id)
        )
        rows = await self._session.scalars(stmt.limit(limit).offset(offset))
        return [to_record(RiskEventRecord, row) for row in rows]


class BalanceSnapshotRepository:
    """One person's balance snapshots."""

    def __init__(self, session: AsyncSession, owner: int) -> None:
        self._session = session
        self._owner = owner

    async def add(self, snapshot: BalanceSnapshotRecord) -> None:
        existing = await self._session.get(BalanceSnapshot, snapshot.id)
        if existing is not None and existing.user_id != self._owner:
            raise OwnershipError(f"balance snapshot {snapshot.id} belongs to someone else")
        await self._session.merge(BalanceSnapshot(user_id=self._owner, **to_values(snapshot)))
        await self._session.flush()

    async def latest(self, account_type: AccountType) -> BalanceSnapshotRecord | None:
        stmt = (
            select(BalanceSnapshot)
            .where(
                BalanceSnapshot.user_id == self._owner,
                BalanceSnapshot.account_type == account_type,
            )
            .order_by(BalanceSnapshot.taken_at.desc())
            .limit(1)
        )
        row = await self._session.scalar(stmt)
        return to_record(BalanceSnapshotRecord, row) if row else None

    async def list_recent(
        self, account_type: AccountType, *, limit: int = 100, offset: int = 0
    ) -> list[BalanceSnapshotRecord]:
        limit, offset = page(limit, offset)
        stmt = (
            select(BalanceSnapshot)
            .where(
                BalanceSnapshot.user_id == self._owner,
                BalanceSnapshot.account_type == account_type,
            )
            .order_by(BalanceSnapshot.taken_at.desc())
        )
        rows = await self._session.scalars(stmt.limit(limit).offset(offset))
        return [to_record(BalanceSnapshotRecord, row) for row in rows]


class AppSettingsRepository:
    """Small key/value store for the settings of the whole installation (the admin's: log level,
    the Quotex host...). A person's own settings are in `UserSettingsRepository`."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def set(self, key: str, value: JsonScalar, *, now: datetime) -> None:
        await self._session.merge(AppSetting(key=key, value=value, updated_at=now))
        await self._session.flush()

    async def get(self, key: str) -> AppSettingRecord | None:
        row = await self._session.get(AppSetting, key)
        return to_record(AppSettingRecord, row) if row else None

    async def all(self) -> list[AppSettingRecord]:
        rows = await self._session.scalars(select(AppSetting).order_by(AppSetting.key))
        return [to_record(AppSettingRecord, row) for row in rows]

    async def delete(self, key: str) -> bool:
        result = await self._session.execute(delete(AppSetting).where(AppSetting.key == key))
        await self._session.flush()
        return result.rowcount > 0  # type: ignore[attr-defined, no-any-return]


class UserSettingsRepository:
    """One person's settings: the engine's on/off, REAL allowed, brokers off, risk limits, the kill
    switch, paused groups (decision D-87)."""

    def __init__(self, session: AsyncSession, owner: int) -> None:
        self._session = session
        self._owner = owner

    async def set(self, key: str, value: JsonScalar, *, now: datetime) -> None:
        await self._session.merge(
            UserSetting(user_id=self._owner, key=key, value=value, updated_at=now)
        )
        await self._session.flush()

    async def get(self, key: str) -> AppSettingRecord | None:
        row = await self._session.get(UserSetting, (self._owner, key))
        return to_record(AppSettingRecord, row) if row else None

    async def all(self) -> list[AppSettingRecord]:
        rows = await self._session.scalars(
            select(UserSetting).where(UserSetting.user_id == self._owner).order_by(UserSetting.key)
        )
        return [to_record(AppSettingRecord, row) for row in rows]

    async def delete(self, key: str) -> bool:
        result = await self._session.execute(
            delete(UserSetting).where(UserSetting.user_id == self._owner, UserSetting.key == key)
        )
        await self._session.flush()
        return result.rowcount > 0  # type: ignore[attr-defined, no-any-return]
