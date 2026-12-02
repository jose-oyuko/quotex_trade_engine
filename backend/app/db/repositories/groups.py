from __future__ import annotations

from dataclasses import replace

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Group, GroupSettings
from app.db.repositories._mapping import to_record, to_values
from app.domain.enums import GroupSource
from app.domain.records import GroupRecord, GroupSettingsRecord


class GroupRepository:
    """One person's groups. A group of someone else is never found, changed or deleted here."""

    def __init__(self, session: AsyncSession, owner: int) -> None:
        self._session = session
        self._owner = owner

    async def _owns(self, group_id: int) -> bool:
        stmt = select(Group.id).where(Group.id == group_id, Group.user_id == self._owner)
        return (await self._session.scalar(stmt)) is not None

    async def add(self, group: GroupRecord) -> GroupRecord:
        """Insert a group; returns it with the database-assigned id."""
        row = Group(user_id=self._owner, **{k: v for k, v in to_values(group).items() if k != "id"})
        self._session.add(row)
        await self._session.flush()
        return replace(group, id=row.id)

    async def get(self, group_id: int) -> GroupRecord | None:
        row = await self._session.scalar(
            select(Group).where(Group.id == group_id, Group.user_id == self._owner)
        )
        return to_record(GroupRecord, row) if row else None

    async def get_by_chat_id(self, telegram_chat_id: int) -> GroupRecord | None:
        row = await self._session.scalar(
            select(Group).where(
                Group.telegram_chat_id == telegram_chat_id, Group.user_id == self._owner
            )
        )
        return to_record(GroupRecord, row) if row else None

    async def list_all(
        self, *, enabled_only: bool = False, source: GroupSource | None = None
    ) -> list[GroupRecord]:
        stmt = select(Group).where(Group.user_id == self._owner).order_by(Group.id)
        if enabled_only:
            stmt = stmt.where(Group.enabled.is_(True))
        if source is not None:
            stmt = stmt.where(Group.source == source)
        return [to_record(GroupRecord, row) for row in await self._session.scalars(stmt)]

    async def update(self, group: GroupRecord) -> None:
        """Update title, enabled flag and broker. Raises LookupError if the group does not exist."""
        row = await self._session.scalar(
            select(Group).where(Group.id == group.id, Group.user_id == self._owner)
        )
        if row is None:
            raise LookupError(f"group {group.id} not found")
        row.title = group.title
        row.enabled = group.enabled
        row.broker = group.broker
        row.updated_at = group.updated_at
        await self._session.flush()

    async def delete(self, group_id: int) -> bool:
        """Delete a group and its settings. Fails (IntegrityError) if signals, chains or trades
        still refer to it: disable the group instead."""
        if not await self._owns(group_id):
            return False
        await self._session.execute(delete(GroupSettings).where(GroupSettings.group_id == group_id))
        result = await self._session.execute(
            delete(Group).where(Group.id == group_id, Group.user_id == self._owner)
        )
        await self._session.flush()
        return result.rowcount > 0  # type: ignore[attr-defined, no-any-return]

    async def save_settings(self, settings: GroupSettingsRecord) -> None:
        """Raises LookupError if the group is not this person's."""
        if not await self._owns(settings.group_id):
            raise LookupError(f"group {settings.group_id} not found")
        await self._session.merge(GroupSettings(**to_values(settings)))
        await self._session.flush()

    async def get_settings(self, group_id: int) -> GroupSettingsRecord | None:
        row = await self._session.scalar(
            select(GroupSettings)
            .join(Group, Group.id == GroupSettings.group_id)
            .where(GroupSettings.group_id == group_id, Group.user_id == self._owner)
        )
        return to_record(GroupSettingsRecord, row) if row else None

    async def list_settings(self) -> list[GroupSettingsRecord]:
        rows = await self._session.scalars(
            select(GroupSettings)
            .join(Group, Group.id == GroupSettings.group_id)
            .where(Group.user_id == self._owner)
            .order_by(GroupSettings.group_id)
        )
        return [to_record(GroupSettingsRecord, row) for row in rows]
