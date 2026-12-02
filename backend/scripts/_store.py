"""Opening the application's encrypted store from the command-line tools, so that they read and
write the same logins as the dashboard (decision D-67) instead of a file or `.env` of their own.

The store is one person's (decision D-87): the admin's unless `--user NAME` says otherwise."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.core.clock import SystemClock
from app.core.config import Settings
from app.db.engine import create_engine, create_session_factory
from app.db.migrations import schema_is_current
from app.db.models import User
from app.domain.enums import UserRole
from app.engine.flags import EngineFlags
from app.engine.logins import resolve_settings
from app.vault.crypto import Cipher
from app.vault.store import SecretStore


class StoreUnavailableError(Exception):
    """The store cannot be opened; the message says what to do."""


@dataclass(slots=True)
class Store:
    engine: AsyncEngine
    vault: SecretStore
    flags: EngineFlags
    owner: int  # whose logins and flags these are

    async def close(self) -> None:
        await self.engine.dispose()


async def find_owner(factory: async_sessionmaker[AsyncSession], user: str | None) -> int:
    """The number of the person `user` names, or the first admin when no name is given. Raises
    `StoreUnavailableError` if there is no such person."""
    async with factory() as session:
        if user is not None:
            found = await session.scalar(select(User.id).where(User.username == user))
            if found is None:
                raise StoreUnavailableError(f"There is no account called {user!r}.")
            return int(found)
        admin = await session.scalar(
            select(User.id).where(User.role == UserRole.ADMIN).order_by(User.id).limit(1)
        )
    if admin is None:
        raise StoreUnavailableError(
            "There is no account yet: open the dashboard and create the owner account first."
        )
    return int(admin)


async def owner_id(settings: Settings, user: str | None = None) -> int:
    """The number of a person (the admin unless `user` is given), for tools that do not need the
    stored logins. Raises `StoreUnavailableError` if there is no database or no such account."""
    if not settings.database_path.exists():
        raise StoreUnavailableError(
            "There is no database yet: run `npm start` once (it prepares everything), then try "
            "again."
        )
    engine = create_engine(settings.database_url)
    try:
        return await find_owner(create_session_factory(engine), user)
    finally:
        await engine.dispose()


async def open_store(settings: Settings, user: str | None = None) -> Store:
    """The vault of one person (the admin unless `user` is given). Raises `StoreUnavailableError`
    if there is no database yet, it is out of date, there is no such account, or there is no usable
    `SECRET_KEY`."""
    if not settings.database_path.exists():
        raise StoreUnavailableError(
            "There is no database yet: run `npm start` once (it prepares everything), then try "
            "again."
        )
    engine = create_engine(settings.database_url)
    try:
        if not await schema_is_current(engine):
            raise StoreUnavailableError("The database is out of date: run `npm run db:upgrade`.")
        cipher = Cipher(settings.secret_key.get_secret_value() if settings.secret_key else None)
        if cipher.status() != "ok":
            raise StoreUnavailableError(
                "SECRET_KEY in backend/.env is missing or not valid: run `npm run key:create`."
            )
        clock = SystemClock()
        factory = create_session_factory(engine)
        owner = await find_owner(factory, user)
    except BaseException:
        await engine.dispose()
        raise
    return Store(
        engine,
        SecretStore(factory, cipher, clock, owner),
        EngineFlags(factory, clock, owner),
        owner,
    )


async def with_stored_logins(settings: Settings, user: str | None = None) -> Settings:
    """`settings` with the logins stored on the dashboard filled in (by one person: the admin
    unless `user` is given). Without a usable store (a new installation, no key, no such account)
    the settings come back unchanged: `.env` alone is used, as before."""
    try:
        store = await open_store(settings, user)
    except StoreUnavailableError:
        return settings
    try:
        return await resolve_settings(settings, store.vault, allow_real=False)
    finally:
        await store.close()
