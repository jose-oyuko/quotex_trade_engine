"""The secrets the dashboard stores, encrypted, in the database.

The API only ever learns whether a secret is set and whether it can be read; the value goes in and
never comes out through it. (Later phases read values inside the process, with `get`, to log in to
Quotex and Telegram.)
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

import structlog
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.clock import Clock
from app.db.models import StoredSecret
from app.vault.crypto import Cipher
from app.vault.errors import (
    InvalidSecretError,
    SecretUnreadableError,
    UnknownSecretError,
    VaultError,
)

log = structlog.get_logger()

MAX_VALUE_LENGTH = 512


def _number(value: str) -> str:
    if not value.strip().isdigit() or int(value) <= 0:
        raise InvalidSecretError("The Telegram API id is a number (digits only).")
    return value.strip()


@dataclass(slots=True, frozen=True)
class SecretKind:
    name: str
    label: str
    help: str
    group: str = "logins"  # which part of the Settings page shows it
    internal: bool = False  # only the application writes it (a login session), never the API
    check: Callable[[str], str] | None = None


# What can be stored. The owner types the first seven through the dashboard; the Telegram session
# and phone are written by the application itself when a login succeeds (and are never accepted
# from, or shown by, the API).
KINDS: tuple[SecretKind, ...] = (
    SecretKind("quotex_email", "Quotex email", "The email you log in to Quotex with."),
    SecretKind("quotex_password", "Quotex password", "Your Quotex password."),
    SecretKind(
        "telegram_api_id",
        "Telegram API id",
        "From https://my.telegram.org, 'API development tools'. A number.",
        group="telegram",
        check=_number,
    ),
    SecretKind(
        "telegram_api_hash",
        "Telegram API hash",
        "From https://my.telegram.org, 'API development tools'.",
        group="telegram",
    ),
    SecretKind(
        "deriv_app_id",
        "Deriv app id",
        "From Deriv's developer site (https://developers.deriv.com), 'Register an application'.",
        group="deriv",
    ),
    SecretKind(
        "deriv_token_demo",
        "Deriv demo token",
        "A token of your Deriv demo account, with the Read and Trade permissions only.",
        group="deriv",
    ),
    SecretKind(
        "deriv_token_real",
        "Deriv real token",
        "Optional. A token of your Deriv real-money account, with Read and Trade only. It is used "
        "only when real money is allowed and chosen.",
        group="deriv",
    ),
    SecretKind("quotex_session", "Quotex login", "Set by the login.", "logins", True),
    SecretKind("telegram_phone", "Telegram phone", "Set by the login.", "telegram", True),
    SecretKind("telegram_session", "Telegram login", "Set by the login.", "telegram", True),
    # The bot that sends the links (Phase 37): the admin's, set through its own endpoint.
    SecretKind("telegram_bot_token", "Telegram bot token", "From @BotFather.", "bot", True),
)
KIND_BY_NAME = {kind.name: kind for kind in KINDS}


@dataclass(slots=True, frozen=True)
class SecretStatus:
    name: str
    label: str
    help: str
    group: str
    set: bool
    readable: bool
    updated_at: datetime | None


@dataclass(slots=True, frozen=True)
class VaultStatus:
    key: str  # `ok`, `missing` or `invalid`
    secrets: list[SecretStatus]


def _kind(name: str, *, internal_ok: bool = False) -> SecretKind:
    kind = KIND_BY_NAME.get(name)
    if kind is None or (kind.internal and not internal_ok):
        raise UnknownSecretError(f"There is no secret called {name!r}.")
    return kind


class SecretStore:
    """One person's stored logins (decision D-87). Another person's are never read or written
    through it, and the encryption would refuse them if they were."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        cipher: Cipher,
        clock: Clock,
        owner: int,
    ) -> None:
        self._sessions = session_factory
        self._cipher = cipher
        self._clock = clock
        self._owner = owner

    async def reseal_legacy(self) -> int:
        """Seal again, for this person, what was stored before people were told apart (`v1`).
        Done at start-up for the admin, whose logins those are. Returns how many were sealed
        again; one that cannot be read (no key, a wrong key) is left as it was."""
        if self._cipher.status() != "ok":
            return 0
        resealed = 0
        async with self._sessions() as session, session.begin():
            rows = await session.scalars(
                select(StoredSecret).where(StoredSecret.user_id == self._owner)
            )
            for row in rows:
                if not self._cipher.is_legacy(row.ciphertext):
                    continue
                try:
                    plain = self._cipher.decrypt_legacy(row.name, row.ciphertext)
                except SecretUnreadableError:
                    log.warning("secret_unreadable", name=row.name)
                    continue
                row.ciphertext = self._cipher.encrypt(self._owner, row.name, plain)
                resealed += 1
        if resealed:
            log.info("secrets_resealed", count=resealed)
        return resealed

    async def status(self) -> VaultStatus:
        """What is stored, without any value. `readable` is False when the key is missing or is not
        the one the value was stored with."""
        async with self._sessions() as session:
            rows = {
                row.name: row
                for row in await session.scalars(
                    select(StoredSecret).where(StoredSecret.user_id == self._owner)
                )
            }
        key = self._cipher.status()
        items: list[SecretStatus] = []
        for kind in KINDS:
            if kind.internal:
                continue  # the application's own; see `has` and `get`
            row = rows.get(kind.name)
            readable = False
            if row is not None and key == "ok":
                try:
                    self._cipher.decrypt(self._owner, kind.name, row.ciphertext)
                    readable = True
                except SecretUnreadableError:
                    readable = False
            items.append(
                SecretStatus(
                    kind.name,
                    kind.label,
                    kind.help,
                    kind.group,
                    row is not None,
                    readable,
                    row.updated_at if row else None,
                )
            )
        return VaultStatus(key, items)

    async def put(self, name: str, value: str, *, internal_ok: bool = False) -> None:
        """Store `value` (replacing any earlier one, readable or not). `internal_ok` is for the
        application's own entries (a login session); the API never sets it."""
        kind = _kind(name, internal_ok=internal_ok)
        value = value.strip() if name in {"quotex_email", "telegram_api_id"} else value
        if not value or not value.strip():
            raise InvalidSecretError(f"{kind.label} must not be empty.")
        if len(value) > MAX_VALUE_LENGTH or "\x00" in value:
            raise InvalidSecretError(f"{kind.label} is too long or contains an invalid character.")
        if kind.check is not None:
            value = kind.check(value)
        sealed = self._cipher.encrypt(self._owner, name, value)  # raises if the key is bad
        now = self._clock.now()
        async with self._sessions() as session, session.begin():
            row = await session.get(StoredSecret, (self._owner, name))
            if row is None:
                session.add(
                    StoredSecret(
                        user_id=self._owner,
                        name=name,
                        ciphertext=sealed,
                        created_at=now,
                        updated_at=now,
                    )
                )
            else:
                row.ciphertext = sealed
                row.updated_at = now
        log.info("secret_stored", name=name)  # the name only, never the value

    async def delete(self, name: str, *, internal_ok: bool = False) -> None:
        _kind(name, internal_ok=internal_ok)
        async with self._sessions() as session, session.begin():
            await session.execute(
                delete(StoredSecret).where(
                    StoredSecret.user_id == self._owner, StoredSecret.name == name
                )
            )
        log.info("secret_removed", name=name)

    async def has(self, name: str) -> bool:
        """Whether something is stored under `name` (readable or not)."""
        _kind(name, internal_ok=True)
        async with self._sessions() as session:
            return await session.get(StoredSecret, (self._owner, name)) is not None

    async def get(self, name: str) -> str | None:
        """The plain value, for the application's own use (never for an API answer). None if not
        set. Raises a `VaultError` if the key is missing/wrong or the value is damaged."""
        _kind(name, internal_ok=True)
        async with self._sessions() as session:
            row = await session.get(StoredSecret, (self._owner, name))
        if row is None:
            return None
        try:
            return self._cipher.decrypt(self._owner, name, row.ciphertext)
        except VaultError:
            log.warning("secret_unreadable", name=name)
            raise
