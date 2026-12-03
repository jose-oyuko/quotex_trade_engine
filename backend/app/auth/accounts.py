"""Invitations, password resets and the people of the installation (Phase 36, D-88, D-89).

A **link** is a one-time secret the admin copies and sends by hand: an invitation (to make an
account) or a reset (a new password for one). Only the SHA-256 of the secret is stored, like a login
session's token (D-60), so a copy of the database holds no usable link. A link works once, expires,
and can be cancelled. Every way a link can be unusable (never existed, used, expired, cancelled, the
wrong kind) gets the same answer, so a guesser learns nothing; guessing is throttled per visitor.

"Forgot password?" is a request the admin sees and answers with a reset link, or, for a person who
connected their Telegram to the Telegram bot (Phase 37), a reset link the bot sends by itself. The
page that takes it answers the same for every username, so it cannot be used to find out who has an
account, or who is connected.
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

from app.auth.delivery import Channel, DeliveryResult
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
from app.core.tasks import TaskSupervisor
from app.db.models import AccountLink, AuthSession, ResetRequest, User
from app.domain.enums import LinkKind, UserRole

log = structlog.get_logger()

INVITE_DEFAULT_HOURS = 72  # three days
RESET_DEFAULT_HOURS = 1
MIN_HOURS = 1
MAX_HOURS = 24 * 30  # a month
MAX_NOTE = 200
CONNECT_MINUTES = 15  # a code from the Account page's "Connect Telegram"
BOT_RESETS_PER_HOUR = 3  # reset links the bot sends for one account, however often it is asked
MAX_CODE_LENGTH = 100  # a deep-link code is at most 64 characters; anything longer is not one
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
class StartResult:
    """What the bot should say to somebody who pressed Start with a code."""

    kind: Literal["invite", "connect", "invalid", "taken"]
    url: str | None = None  # an invitation's sign-up address
    username: str | None = None  # the account a connect code tied this chat to
    expires_at: datetime | None = None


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
    telegram_connected: bool
    requested_at: datetime


def _state(link: AccountLink, now: datetime) -> LinkState:
    if link.cancelled_at is not None:
        return "cancelled"
    if link.used_at is not None:
        return "used"
    if link.expires_at <= now:
        return "expired"
    return "pending"


def _reset_text(origin: str, secret: str) -> str:
    return (
        "A new password for your Quotex Trade Engine account.\n\n"
        "Open this link to choose it. It works once, for one hour:\n"
        f"{origin}/reset#{secret}\n\n"
        "If you did not ask for this, ignore this message."
    )


class AccountService:
    def __init__(
        self,
        auth: AuthService,
        session_factory: async_sessionmaker[AsyncSession],
        clock: Clock,
        tasks: TaskSupervisor | None = None,
    ) -> None:
        self._auth = auth
        self._sessions = session_factory
        self._clock = clock
        self._tasks = tasks
        self._channel: Channel | None = None
        self._bot_resets_in_flight: dict[int, int] = {}  # asked, not yet made (see request_reset)

    def attach_channel(self, channel: Channel) -> None:
        """Where messages can be sent besides the admin's hands (the Telegram bot, Phase 37)."""
        self._channel = channel

    @property
    def channel_ready(self) -> bool:
        return self._channel is not None and self._channel.available

    # --- making links (the admin) ---

    @staticmethod
    def _lifetime(hours: int) -> timedelta:
        if not MIN_HOURS <= hours <= MAX_HOURS:
            raise InvalidAccountError(
                f"A link can last from {MIN_HOURS} hour to {MAX_HOURS // 24} days."
            )
        return timedelta(hours=hours)

    async def create_invitation(
        self,
        admin: UserInfo,
        *,
        note: str | None,
        hours: int = INVITE_DEFAULT_HOURS,
        origin: str | None = None,
    ) -> tuple[LinkInfo, str]:
        """A new invitation. Returns it and its secret, which is shown once and never again."""
        text = (note or "").strip()
        if len(text) > MAX_NOTE:
            raise InvalidAccountError(f"The note can be at most {MAX_NOTE} characters.")
        return await self._create(
            admin, LinkKind.INVITE, hours, note=text or None, user_id=None, origin=origin
        )

    async def _resettable(self, user_id: int) -> User:
        async with self._sessions() as session:
            target = await session.get(User, user_id)
        if target is None:
            raise PersonNotFoundError("There is no such person.")
        if target.role is UserRole.ADMIN:
            raise CannotDeactivateAdminError(
                "The admin's password is changed on the machine that runs the application: "
                "`npm run owner:reset`."
            )
        return target

    async def create_reset(
        self, admin: UserInfo, user_id: int, *, hours: int = RESET_DEFAULT_HOURS
    ) -> tuple[LinkInfo, str]:
        """A new password link for one person; it also answers their "Forgot password?"."""
        await self._resettable(user_id)
        return await self._create(admin, LinkKind.RESET, hours, note=None, user_id=user_id)

    async def _create(
        self,
        admin: UserInfo,
        kind: LinkKind,
        hours: int,
        *,
        note: str | None,
        user_id: int | None,
        origin: str | None = None,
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
                origin=origin,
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
            link = await session.get(AccountLink, link_id)
            chat = None if link is None else link.telegram_chat_id
            if chat is not None and await session.scalar(
                select(func.count()).select_from(User).where(User.telegram_chat_id == chat)
            ):
                chat = None  # that Telegram already belongs to an account: no second one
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
                telegram_chat_id=chat,  # the chat that opened the invitation in the bot, if any
                telegram_username=link.telegram_name if link is not None and chat else None,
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

    async def request_reset(self, username: str, *, client: str, origin: str | None = None) -> None:
        """This person forgot their password. If their Telegram is connected and the bot works, a
        reset link is sent there (at most three an hour per account); otherwise the admin is told.
        Says nothing about whether the name exists or who is connected, and answers at most five
        times from one address in a quarter of an hour."""
        key = f"forgot:{client}"
        if (locked := self._auth.throttle.seconds_locked(key)) > 0:
            raise ThrottledError(locked)
        self._auth.throttle.failed(key)  # every request counts: this is the limit
        now = self._clock.now()
        by_bot = False
        async with self._sessions() as session, session.begin():
            user = await session.scalar(select(User).where(User.username == username.strip()))
            if user is None or not user.active or user.role is UserRole.ADMIN:
                return  # nothing to say: the page answers the same (the admin's is on the machine)
            user_id = user.id
            if (
                origin
                and user.telegram_chat_id is not None
                and self.channel_ready
                and self._tasks is not None
            ):
                made = await self._bot_resets_last_hour(session, user_id, now)
                # no `await` from here to the increment: two asks at once cannot share a slot
                if made + self._bot_resets_in_flight.get(user_id, 0) < BOT_RESETS_PER_HOUR:
                    self._bot_resets_in_flight[user_id] = (
                        self._bot_resets_in_flight.get(user_id, 0) + 1
                    )
                    by_bot = True  # the bot sends it in the background; the page answers at once
            if not by_bot:
                await self._ensure_request(session, user_id, now)
        if by_bot and origin and self._tasks is not None:
            self._tasks.spawn(self._send_own_reset(user_id, origin), name=f"reset-by-bot-{user_id}")
            log.info("reset_by_bot_asked", user=user_id)

    async def _ensure_request(self, session: AsyncSession, user_id: int, now: datetime) -> None:
        waiting = await session.scalar(
            select(func.count())
            .select_from(ResetRequest)
            .where(ResetRequest.user_id == user_id, ResetRequest.resolved_at.is_(None))
        )
        if not waiting:
            session.add(ResetRequest(user_id=user_id, requested_at=now))
            log.info("reset_requested", user=user_id)

    @staticmethod
    async def _bot_resets_last_hour(session: AsyncSession, user_id: int, now: datetime) -> int:
        """Reset links the person asked for themselves (made in their own name) in the last hour."""
        return int(
            await session.scalar(
                select(func.count())
                .select_from(AccountLink)
                .where(
                    AccountLink.kind == LinkKind.RESET,
                    AccountLink.user_id == user_id,
                    AccountLink.created_by == user_id,
                    AccountLink.created_at > now - timedelta(hours=1),
                )
            )
            or 0
        )

    async def _send_own_reset(self, user_id: int, origin: str) -> None:
        """Make a reset link in the person's own name and send it to their Telegram. If it cannot be
        sent, the admin is told instead (their request waits on the Users page). Never raises."""
        link_id: int | None = None
        counted = False
        outcome: DeliveryResult = "failed"
        try:
            async with self._sessions() as session:
                row = await session.get(User, user_id)
            if row is not None:
                link, secret = await self._create(
                    UserInfo.of(row),
                    LinkKind.RESET,
                    RESET_DEFAULT_HOURS,
                    note=None,
                    user_id=user_id,
                    origin=origin,
                )
                link_id = link.id
                self._bot_resets_in_flight[user_id] -= 1  # now counted in the database
                counted = True
                outcome = await self._send(user_id, _reset_text(origin, secret))
        except Exception:
            log.warning("reset_by_bot_failed", user=user_id, exc_info=True)
        if not counted:
            self._bot_resets_in_flight[user_id] = self._bot_resets_in_flight.get(user_id, 1) - 1
        if outcome == "sent":
            log.info("reset_sent_by_bot", user=user_id)
            return
        try:
            async with self._sessions() as session, session.begin():
                if link_id is not None:
                    await session.execute(
                        update(AccountLink)
                        .where(AccountLink.id == link_id, AccountLink.used_at.is_(None))
                        .values(cancelled_at=self._clock.now())
                    )
                await self._ensure_request(session, user_id, self._clock.now())
        except Exception:
            log.warning("reset_fallback_failed", user=user_id, exc_info=True)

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
            ResetRequestInfo(
                r.id,
                u.id,
                u.username,
                u.telegram_username,
                u.telegram_chat_id is not None,
                r.requested_at,
            )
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

    # --- the Telegram bot (Phase 37, decision D-88) ---

    async def _send(self, user_id: int, text: str) -> DeliveryResult:
        """Send a text to the person's connected Telegram. Remembers when Telegram refuses (they
        blocked the bot), so the admin can see it and copy a link instead."""
        if self._channel is None or not self._channel.available:
            return "unavailable"
        async with self._sessions() as session:
            user = await session.get(User, user_id)
        if user is None or user.telegram_chat_id is None:
            return "not_connected"
        outcome = await self._channel.send(user.telegram_chat_id, text)
        was_blocked = user.telegram_blocked_at is not None
        if (outcome == "blocked" and not was_blocked) or (outcome == "sent" and was_blocked):
            async with self._sessions() as session, session.begin():
                await session.execute(
                    update(User)
                    .where(User.id == user_id)
                    .values(telegram_blocked_at=self._clock.now() if outcome == "blocked" else None)
                )
        return outcome

    async def send_reset(
        self, admin: UserInfo, user_id: int, *, origin: str, hours: int = RESET_DEFAULT_HOURS
    ) -> DeliveryResult:
        """The admin's "Send by Telegram": make a reset link and have the bot send it. The link is
        not shown to the admin. If it could not be sent, it is cancelled and nothing is left over:
        the admin copies a new link instead."""
        target = await self._resettable(user_id)
        if not self.channel_ready:
            return "unavailable"
        if target.telegram_chat_id is None:
            return "not_connected"  # nothing is made, so nothing is left over
        link, secret = await self._create(
            admin, LinkKind.RESET, hours, note=None, user_id=user_id, origin=origin
        )
        outcome = await self._send(user_id, _reset_text(origin, secret))
        if outcome != "sent":
            async with self._sessions() as session, session.begin():
                await session.execute(
                    update(AccountLink)
                    .where(AccountLink.id == link.id, AccountLink.used_at.is_(None))
                    .values(cancelled_at=self._clock.now())
                )
        log.info("reset_sent_by_admin", user=user_id, outcome=outcome)
        return outcome

    def notify(self, user_id: int, text: str) -> None:
        """Tell a person something about their account (deactivated, reactivated) by Telegram, in
        the background. Silent if they are not connected or the bot is off; never raises."""
        if self._tasks is None or not self.channel_ready:
            return

        async def run() -> None:
            try:
                await self._send(user_id, text)
            except Exception:
                log.warning("notice_failed", user=user_id, exc_info=True)

        self._tasks.spawn(run(), name=f"notice-{user_id}")

    async def create_connect_code(self, user: UserInfo) -> tuple[str, datetime]:
        """A code for "Connect Telegram" on the Account page: the person opens the bot with it and
        presses Start. One at a time per person (an earlier one stops working); 15 minutes."""
        now = self._clock.now()
        secret = secrets.token_urlsafe(32)
        expires = now + timedelta(minutes=CONNECT_MINUTES)
        async with self._sessions() as session, session.begin():
            await session.execute(
                update(AccountLink)
                .where(
                    AccountLink.kind == LinkKind.CONNECT,
                    AccountLink.user_id == user.id,
                    AccountLink.used_at.is_(None),
                    AccountLink.cancelled_at.is_(None),
                )
                .values(cancelled_at=now)
            )
            session.add(
                AccountLink(
                    kind=LinkKind.CONNECT,
                    token_hash=hash_token(secret),
                    created_by=user.id,
                    created_at=now,
                    expires_at=expires,
                    user_id=user.id,
                )
            )
        log.info("connect_code_made", user=user.id)
        return secret, expires

    async def disconnect_telegram(self, user: UserInfo) -> UserInfo:
        """Stop sending to this person's Telegram (the next reset goes to the admin instead)."""
        async with self._sessions() as session, session.begin():
            row = await session.get(User, user.id)
            if row is None:
                raise PersonNotFoundError("There is no such person.")
            row.telegram_chat_id = None
            row.telegram_blocked_at = None
            row.updated_at = self._clock.now()
            info = UserInfo.of(row)
        log.info("telegram_disconnected", user=user.id)
        return info

    async def chat_seen(self, chat_id: int) -> None:
        """Somebody wrote to the bot from this chat: if they had blocked it, they have not now."""
        async with self._sessions() as session, session.begin():
            await session.execute(
                update(User)
                .where(User.telegram_chat_id == chat_id, User.telegram_blocked_at.is_not(None))
                .values(telegram_blocked_at=None)
            )

    async def start_with_code(self, code: str, *, chat_id: int, name: str | None) -> StartResult:
        """Somebody pressed Start in the bot with `code`. An invitation's code: remember the chat
        for the account it will make and give the sign-up address. A connect code: tie the chat
        to the account that made it. Anything else (unknown, used, expired, cancelled, a reset's
        secret) gets the same answer, `invalid`, so a guesser learns nothing."""
        invalid = StartResult("invalid")
        code = code.strip()
        if not code or len(code) > MAX_CODE_LENGTH:
            return invalid
        now = self._clock.now()
        async with self._sessions() as session, session.begin():
            link = await session.scalar(
                select(AccountLink).where(AccountLink.token_hash == hash_token(code))
            )
            if link is None or _state(link, now) != "pending":
                return invalid
            if link.kind is LinkKind.INVITE:
                if not link.origin:
                    return invalid  # made before the bot existed: it has no address to send
                if link.telegram_chat_id not in (None, chat_id):
                    return invalid  # somebody else already opened it in the bot
                link.telegram_chat_id = chat_id
                link.telegram_name = name
                log.info("invitation_opened_in_bot", link=link.id)
                return StartResult(
                    "invite", url=f"{link.origin}/invite#{code}", expires_at=link.expires_at
                )
            if link.kind is not LinkKind.CONNECT or link.user_id is None:
                return invalid
            user = await session.get(User, link.user_id)
            if user is None or not user.active:
                return invalid
            owner = await session.scalar(
                select(User.id).where(User.telegram_chat_id == chat_id, User.id != user.id)
            )
            if owner is not None:
                return StartResult("taken")
            link.used_at = now
            user.telegram_chat_id = chat_id
            user.telegram_blocked_at = None
            if name:
                user.telegram_username = name
            user.updated_at = now
            log.info("telegram_connected", user=user.id)
            return StartResult("connect", username=user.username)
