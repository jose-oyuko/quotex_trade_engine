"""What a person decided about their engine, remembered in the database (decisions D-63, D-87)."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.clock import Clock
from app.db.repositories import UserSettingsRepository
from app.domain.enums import Broker

KEY_DESIRED = "engine.desired"  # True: start the engine when the application starts
KEY_ALLOW_REAL = "engine.allow_real"  # True: switching to the REAL account is permitted


def broker_key(broker: Broker) -> str:
    """False: the owner switched this broker off (decision D-81); missing or True: on."""
    return f"broker.{broker.value}.enabled"


class EngineFlags:
    def __init__(
        self, session_factory: async_sessionmaker[AsyncSession], clock: Clock, owner: int
    ) -> None:
        self._sessions = session_factory
        self._clock = clock
        self._owner = owner

    async def _get(self, key: str) -> bool | None:
        async with self._sessions() as session:
            row = await UserSettingsRepository(session, self._owner).get(key)
        return row.value if row is not None and isinstance(row.value, bool) else None

    async def _set(self, key: str, value: bool) -> None:
        async with self._sessions() as session, session.begin():
            await UserSettingsRepository(session, self._owner).set(
                key, value, now=self._clock.now()
            )

    async def desired(self) -> bool | None:
        """Whether the owner left the engine running; None if they never decided."""
        return await self._get(KEY_DESIRED)

    async def set_desired(self, value: bool) -> None:
        await self._set(KEY_DESIRED, value)

    async def allow_real(self) -> bool | None:
        return await self._get(KEY_ALLOW_REAL)

    async def set_allow_real(self, value: bool) -> None:
        await self._set(KEY_ALLOW_REAL, value)

    async def brokers_off(self) -> set[Broker]:
        """The brokers the owner switched off."""
        return {broker for broker in Broker if await self._get(broker_key(broker)) is False}

    async def set_broker_enabled(self, broker: Broker, enabled: bool) -> None:
        await self._set(broker_key(broker), enabled)
