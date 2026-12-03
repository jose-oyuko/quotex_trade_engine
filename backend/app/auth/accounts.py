"""Invitations, password resets and the people of the installation (Phase 36, D-88, D-89).

A **link** is a one-time secret the admin copies and sends by hand: an invitation (to make an
account) or a reset (a new password for one). Only the SHA-256 of the secret is stored, like a login
session's token (D-60), so a copy of the database holds no usable link. A link works once, expires,
and can be cancelled. Every way a link can be unusable (never existed, used, expired, cancelled, the
wrong kind) gets the same answer, so a guesser learns nothing; guessing is throttled per visitor.

"Forgot password?" is a request the admin sees and answers with a reset link. The page that takes it
answers the same for every username, so it cannot be used to find out who has an account.
"""

from __future__ import annotations

import re
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal

import structlog
from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.auth.passwords import hash_password_async, password_problem
from app.auth.service import (
    AccountDeactivatedError,
    AuthError,
    AuthService,
    InvalidAccountError,
    ThrottledError,
    UserInfo,
    check_username,
    hash_token,
)
from app.core.clock import Clock
from app.db.models import AccountLink, AuthSession, ResetRequest, User
from app.domain.enums import LinkKind, UserRole

log = structlog.get_logger()

INVITE_DEFAULT_HOURS = 72  # three days
RESET_DEFAULT_HOURS = 1
MIN_HOURS = 1
MAX_HOURS = 24 * 30  # a month
MAX_NOTE = 200
_TELEGRAM_NAME = re.compile(r"^[A-Za-z0-9_]{5,32}$")

type LinkState = Literal["pending", "used", "expired", "cancelled"]


class LinkInvalidError(AuthError):
    """The link is not usable (the same words for every reason)."""


class UsernameTakenError(AuthError):
    """Somebody already has that username."""


class PersonNotFoundError(AuthError):
    """There is no such person."""


class CannotDeactivateAdminError(AuthError):
    """The admin cannot be deactivated or given a reset link: their password is changed on the
    machine (`npm run owner:reset`)."""


class LinkNotPendingError(AuthError):
    """A link that was used, has expired or was cancelled cannot be cancelled."""


@dataclass(slots=True, frozen=True)
class LinkInfo:
    id: int
    kind: LinkKind
    note: str | None
    created_at: datetime
    expires_at: datetime
    state: LinkState
    created_by: str
    user: str | None  # a reset's person
    used_by: str | None  # the person an invitation made
    used_at: datetime | None


@dataclass(slots=True, frozen=True)
class LinkPreview:
    """What a person sees when they open a link, before they choose anything."""

    kind: LinkKind
    expires_at: datetime
    invited_by: str
    username: str | None  # a reset's person


@dataclass(slots=True, frozen=True)
class Person:
    """A person as the admin's list needs them (the engine's state is added by `PeopleService`)."""

    info: UserInfo
    created_at: datetime
    last_seen_at: datetime | None
    open_request: int | None  # the id of a "Forgot password?" waiting for an answer


@dataclass(slots=True, frozen=True)
class ResetRequestInfo:
    id: int
    user_id: int
    username: str
    telegram_username: str | None
    requested_at: datetime


def _state(link: AccountLink, now: datetime) -> LinkState:
    if link.cancelled_at is not None:
        return "cancelled"
    if link.used_at is not None:
        return "used"
    if link.expires_at <= now:
        return "expired"
    return "pending"


class AccountService:
    def __init__(
        self,
        auth: AuthService,
        session_factory: async_sessionmaker[AsyncSession],
        clock: Clock,
    ) -> None:
        self._auth = auth
        self._sessions = session_factory
        self._clock = clock

    # --- making links (the admin) ---

    @staticmethod
    def _lifetime(hours: int) -> timedelta:
        if not MIN_HOURS <= hours <= MAX_HOURS:
            raise InvalidAccountError(
                f"A link can last from {MIN_HOURS} hour to {MAX_HOURS // 24} days."
            )
        return timedelta(hours=hours)

    async def create_invitation(
        self, admin: UserInfo, *, note: str | None, hours: int = INVITE_DEFAULT_HOURS
    ) -> tuple[LinkInfo, str]:
        """A new invitation. Returns it and its secret, which is shown once and never again."""
        text = (note or "").strip()
        if len(text) > MAX_NOTE:
            raise InvalidAccountError(f"The note can be at most {MAX_NOTE} characters.")
        return await self._create(admin, LinkKind.INVITE, hours, note=text or None, user_id=None)

    async def create_reset(
        self, admin: UserInfo, user_id: int, *, hours: int = RESET_DEFAULT_HOURS
    ) -> tuple[LinkInfo, str]:
        """A new password link for one person; it also answers their "Forgot password?"."""
        async with self._sessions() as session:
            target = await session.get(User, user_id)
        if target is None:
            raise PersonNotFoundError("There is no such person.")
        if target.role is UserRole.ADMIN:
            raise CannotDeactivateAdminError(
                "The admin's password is changed on the machine that runs the application: "
                "`npm run owner:reset`."
            )
        return await self._create(admin, LinkKind.RESET, hours, note=None, user_id=user_id)

    async def _create(
        self, admin: UserInfo, kind: LinkKind, hours: int, *, note: str | None, user_id: int | None
    ) -> tuple[LinkInfo, str]:
        lifetime = self._lifetime(hours)
        secret = secrets.token_urlsafe(32)
        now = self._clock.now()
        async with self._sessions() as session, session.begin():
            link = AccountLink(
                kind=kind,
                token_hash=hash_token(secret),
                created_by=admin.id,
                created_at=now,
                expires_at=now + lifetime,
                note=note,
                user_id=user_id,
            )
            session.add(link)
            await session.flush()
            if kind is LinkKind.RESET and user_id is not None:
                await session.execute(
                    update(ResetRequest)
                    .where(ResetRequest.user_id == user_id, ResetRequest.resolved_at.is_(None))
                    .values(resolved_at=now)
                )
            info = await self._info(session, link, now)
        log.info("link_created", kind=kind.value, link=info.id, by=admin.username)
        return info, secret

    async def _info(self, session: AsyncSession, link: AccountLink, now: datetime) -> LinkInfo:
        names = {
            row.id: row.username
            for row in await session.scalars(
                select(User).where(
                    User.id.in_(
                        [i for i in (link.created_by, link.user_id, link.used_by) if i is not None]
                    )
                )
            )
        }
        return LinkInfo(
            id=link.id,
            kind=link.kind,
            note=link.note,
            created_at=link.created_at,
            expires_at=link.expires_at,
            state=_state(link, now),
            created_by=names.get(link.created_by, "?"),
            user=None if link.user_id is None else names.get(link.user_id),
            used_by=None if link.used_by is None else names.get(link.used_by),
            used_at=link.used_at,
        )

    async def links(self, kind: LinkKind, *, limit: int = 100) -> list[LinkInfo]:
        """The newest links of a kind, with their state."""
        now = self._clock.now()
        async with self._sessions() as session:
            rows = await session.scalars(
                select(AccountLink)
                .where(AccountLink.kind == kind)
                .order_by(AccountLink.id.desc())
                .limit(limit)
            )
            return [await self._info(session, row, now) for row in rows]

    async def cancel_link(self, link_id: int) -> LinkInfo:
        now = self._clock.now()
        async with self._sessions() as session, session.begin():
            link = await session.get(AccountLink, link_id)
            if link is None:
                raise PersonNotFoundError("There is no such link.")
            if _state(link, now) != "pending":
                raise LinkNotPendingError(
                    "That link was already used, has expired or was cancelled."
                )
            link.cancelled_at = now
            info = await self._info(session, link, now)
        log.info("link_cancelled", link=link_id)
        return info

    # --- opening a link (anybody holding it) ---

    def _guard(self, client: str) -> None:
        if (locked := self._auth.throttle.seconds_locked(f"link:{client}")) > 0:
            raise ThrottledError(locked)

    async def _live_link(
        self, session: AsyncSession, secret: str, kind: LinkKind, now: datetime
    ) -> AccountLink | None:
        link = await session.scalar(
            select(AccountLink).where(AccountLink.token_hash == hash_token(secret))
        )
        if link is None or link.kind is not kind or _state(link, now) != "pending":
            return None
        return link

    async def preview(self, secret: str, kind: LinkKind, *, client: str) -> LinkPreview:
        """What the link is for, if it can still be used. `LinkInvalidError` otherwise."""
        self._guard(client)
        now = self._clock.now()
        async with self._sessions() as session:
            link = await self._live_link(session, secret, kind, now)
            if link is None:
                self._auth.throttle.failed(f"link:{client}")
                raise LinkInvalidError("This link is not valid (any more).")
            names = {
                row.id: row.username
                for row in await session.scalars(
                    select(User).where(User.id.in_([link.created_by, link.user_id or 0]))
                )
            }
        return LinkPreview(
            kind=kind,
            expires_at=link.expires_at,
            invited_by=names.get(link.created_by, "the admin"),
            username=None if link.user_id is None else names.get(link.user_id),
        )

    async def _claim(
        self, session: AsyncSession, secret: str, kind: LinkKind, now: datetime
    ) -> int:
        """Use the link up, atomically: of two people opening it at once, one gets it. Returns the
        link's id. Rolled back with the rest if what follows fails."""
        result = await session.execute(
            update(AccountLink)
            .where(
                AccountLink.token_hash == hash_token(secret),
                AccountLink.kind == kind,
                AccountLink.used_at.is_(None),
                AccountLink.cancelled_at.is_(None),
                AccountLink.expires_at > now,
            )
            .values(used_at=now)
        )
        if result.rowcount != 1:  # type: ignore[attr-defined]
            raise LinkInvalidError("This link is not valid (any more).")
        return int(
            await session.scalar(
                select(AccountLink.id).where(AccountLink.token_hash == hash_token(secret))
            )
            or 0
        )

    async def accept_invitation(
        self, secret: str, *, username: str, password: str, client: str
    ) -> tuple[UserInfo, str]:
        """Make the account an invitation offers, and log the browser in as it."""
        self._guard(client)
        now = self._clock.now()
        async with self._sessions() as session:
            if await self._live_link(session, secret, LinkKind.INVITE, now) is None:
                self._auth.throttle.failed(f"link:{client}")
                raise LinkInvalidError("This link is not valid (any more).")
        name = check_username(username)
        if (problem := password_problem(password)) is not None:
            raise InvalidAccountError(problem)
        hashed = await hash_password_async(password)
        async with self._sessions() as session, session.begin():
            link_id = await self._claim(session, secret, LinkKind.INVITE, now)
            taken = await session.scalar(
                select(func.count())
                .select_from(User)
                .where(func.lower(User.username) == name.lower())
            )
            if taken:
                raise UsernameTakenError("Somebody already has that username. Choose another.")
            user = User(
                username=name,
                password_hash=hashed,
                role=UserRole.USER,
                created_at=now,
                updated_at=now,
                password_changed_at=now,
                last_seen_at=now,
            )
            session.add(user)
            await session.flush()
            await session.execute(
                update(AccountLink).where(AccountLink.id == link_id).values(used_by=user.id)
            )
            info = UserInfo.of(user)
            token = self._auth.add_session(session, user.id, now)
        self._auth.throttle.succeeded(f"link:{client}")
        log.info("invitation_accepted", username=name, link=link_id)
        return info, token

    async def use_reset(self, secret: str, *, password: str, client: str) -> tuple[UserInfo, str]:
        """Set the new password a reset link offers, end every other session of that person, and
        log this browser in."""
        self._guard(client)
        now = self._clock.now()
        async with self._sessions() as session:
            link = await self._live_link(session, secret, LinkKind.RESET, now)
            if link is None:
                self._auth.throttle.failed(f"link:{client}")
                raise LinkInvalidError("This link is not valid (any more).")
            user_id = link.user_id
        if (problem := password_problem(password)) is not None:
            raise InvalidAccountError(problem)
        hashed = await hash_password_async(password)
        async with self._sessions() as session, session.begin():
            link_id = await self._claim(session, secret, LinkKind.RESET, now)
            user = await session.get(User, user_id) if user_id is not None else None
            if user is None:
                raise LinkInvalidError("This link is not valid (any more).")
            if not user.active:
                raise AccountDeactivatedError(
                    "This account has been deactivated. Ask the person who invited you."
                )
            user.password_hash = hashed
            user.password_changed_at = now
            user.updated_at = now
            user.last_seen_at = now
            await session.execute(delete(AuthSession).where(AuthSession.user_id == user.id))
            await session.execute(
                update(ResetRequest)
                .where(ResetRequest.user_id == user.id, ResetRequest.resolved_at.is_(None))
                .values(resolved_at=now)
            )
            info = UserInfo.of(user)
            token = self._auth.add_session(session, user.id, now)
        self._auth.throttle.succeeded(f"link:{client}")
        log.info("password_reset", username=info.username, link=link_id)
        return info, token

    # --- "Forgot password?" ---

    async def request_reset(self, username: str, *, client: str) -> None:
        """Tell the admin this person forgot their password. Says nothing about whether the name
        exists, and at most five times from one address in a quarter of an hour."""
        key = f"forgot:{client}"
        if (locked := self._auth.throttle.seconds_locked(key)) > 0:
            raise ThrottledError(locked)
        self._auth.throttle.failed(key)  # every request counts: this is the limit
        now = self._clock.now()
        async with self._sessions() as session, session.begin():
            user = await session.scalar(select(User).where(User.username == username.strip()))
            if user is None or not user.active or user.role is UserRole.ADMIN:
                return  # nothing to say: the page answers the same (the admin's is on the machine)
            waiting = await session.scalar(
                select(func.count())
                .select_from(ResetRequest)
                .where(ResetRequest.user_id == user.id, ResetRequest.resolved_at.is_(None))
            )
            if not waiting:
                session.add(ResetRequest(user_id=user.id, requested_at=now))
                log.info("reset_requested", username=user.username)

    async def requests(self) -> list[ResetRequestInfo]:
        async with self._sessions() as session:
            rows = (
                await session.execute(
                    select(ResetRequest, User)
                    .join(User, User.id == ResetRequest.user_id)
                    .where(ResetRequest.resolved_at.is_(None))
                    .order_by(ResetRequest.id)
                )
            ).all()
        return [
            ResetRequestInfo(r.id, u.id, u.username, u.telegram_username, r.requested_at)
            for r, u in rows
        ]

    async def dismiss_request(self, request_id: int) -> None:
        async with self._sessions() as session, session.begin():
            result = await session.execute(
                update(ResetRequest)
                .where(ResetRequest.id == request_id, ResetRequest.resolved_at.is_(None))
                .values(resolved_at=self._clock.now())
            )
            if result.rowcount != 1:  # type: ignore[attr-defined]
                raise PersonNotFoundError("There is no such request.")

    # --- the people (the admin) ---

    async def people(self) -> list[Person]:
        async with self._sessions() as session:
            users = list(await session.scalars(select(User).order_by(User.id)))
            waiting = {
                row.user_id: row.id
                for row in await session.scalars(
                    select(ResetRequest).where(ResetRequest.resolved_at.is_(None))
                )
            }
        return [
            Person(UserInfo.of(u), u.created_at, u.last_seen_at, waiting.get(u.id)) for u in users
        ]

    async def set_active(self, admin: UserInfo, user_id: int, active: bool) -> UserInfo:
        """Deactivate (the person is signed out at once and cannot log in) or reactivate. The admin
        cannot be deactivated."""
        async with self._sessions() as session, session.begin():
            user = await session.get(User, user_id)
            if user is None:
                raise PersonNotFoundError("There is no such person.")
            if user.role is UserRole.ADMIN and not active:
                raise CannotDeactivateAdminError("The admin cannot be deactivated.")
            user.active = active
            user.updated_at = self._clock.now()
            if not active:
                await session.execute(delete(AuthSession).where(AuthSession.user_id == user.id))
            info = UserInfo.of(user)
        log.info("person_active_changed", username=info.username, active=active, by=admin.username)
        return info

    async def sign_out(self, user_id: int) -> UserInfo:
        """End every session of a person (they log in again)."""
        async with self._sessions() as session, session.begin():
            user = await session.get(User, user_id)
            if user is None:
                raise PersonNotFoundError("There is no such person.")
            await session.execute(delete(AuthSession).where(AuthSession.user_id == user.id))
            return UserInfo.of(user)

    async def set_profile(self, user: UserInfo, *, telegram_username: str | None) -> UserInfo:
        """The person's own Telegram @name (so the admin knows where to send them a link)."""
        name = (telegram_username or "").strip().removeprefix("@")
        if name and not _TELEGRAM_NAME.match(name):
            raise InvalidAccountError(
                "A Telegram name is 5 to 32 letters, digits or underscores (the part after the @)."
            )
        async with self._sessions() as session, session.begin():
            row = await session.get(User, user.id)
            if row is None:
                raise PersonNotFoundError("There is no such person.")
            row.telegram_username = name or None
            row.updated_at = self._clock.now()
            return UserInfo.of(row)
