"""The Telegram bot that sends the links (Phase 37, decision D-88).

The owner makes a bot with @BotFather and types its token on the Settings page. This service keeps
the token (in the admin's encrypted store), asks Telegram for what people wrote to the bot (long
polling, outbound only: no webhook, no open port) and answers. It sends **account messages only**:
a sign-up link, a password link, "your account was deactivated / reactivated". Never a trade, a
balance or a signal.

Telegram lets a bot write to a person only after they pressed Start in it, so the first contact is a
`t.me/<bot>?start=<code>` link the admin sends by hand. Pressing Start with a valid code tells the
bot which chat belongs to whom; from then on the bot can reach that person by itself.

The loop never stops the application: every error is logged (without the token, which is also
registered with the log redactor) and answered with a longer wait, and a rejected token turns the
bot off with a message the Settings page shows.
"""

from __future__ import annotations

import asyncio
import random
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

import structlog

from app.auth.accounts import AccountService, StartResult
from app.auth.delivery import Outcome
from app.core.backoff import BackoffPolicy, backoff_delay
from app.core.errors import DomainError
from app.core.logging import forget_secret, register_secret
from app.core.tasks import TaskSupervisor
from app.telegram.bot_api import (
    BotApi,
    BotApiError,
    BotApiFactory,
    BotUpdate,
    token_looks_valid,
)
from app.vault.errors import VaultError
from app.vault.store import SecretStore

log = structlog.get_logger()

POLL_SECONDS = 25  # how long Telegram may hold a request open waiting for news
RETRY = BackoffPolicy(base_s=2.0, cap_s=120.0)
TOKEN_NAME = "telegram_bot_token"  # noqa: S105 - the name of a secret, not a secret

WELCOME = (
    "This bot only sends messages about your Quotex Trade Engine account: sign-up links, password "
    "links and account notices.\n\nTo use it, open the invitation link you were sent, or press "
    '"Connect Telegram" on the Account page.'
)
INVALID = "That code is not valid (any more). Ask for a new link."
TAKEN = "This Telegram is already connected to another account. Disconnect it there first."
OTHER = (
    "I only send account messages (sign-up and password links). There is nothing more to say here."
)


class InvalidBotTokenError(DomainError):
    """The text is not shaped like a bot token."""


class BotTokenRefusedError(DomainError):
    """Telegram does not accept the token."""


class BotUnreachableError(DomainError):
    """Telegram could not be reached to check the token."""


class BotState(StrEnum):
    OFF = "off"  # no token: nothing runs and nothing else is affected
    STARTING = "starting"
    RUNNING = "running"
    ERROR = "error"  # Telegram rejected the token, or it cannot be read


@dataclass(slots=True, frozen=True)
class BotStatus:
    state: BotState
    username: str | None  # the bot's @name, once Telegram has said
    error: str | None  # the last problem, for the Settings page
    token_set: bool


class TokenStore(Protocol):
    async def get(self) -> str | None: ...

    async def put(self, token: str) -> None: ...

    async def delete(self) -> None: ...


class VaultTokenStore:
    """The token lives in the admin's encrypted store, like their other logins."""

    def __init__(self, admin_vault: Callable[[], Awaitable[SecretStore | None]]) -> None:
        self._vault = admin_vault

    async def get(self) -> str | None:
        vault = await self._vault()
        return None if vault is None else await vault.get(TOKEN_NAME)

    async def put(self, token: str) -> None:
        vault = await self._vault()
        if vault is None:
            raise InvalidBotTokenError("There is no admin account yet.")
        await vault.put(TOKEN_NAME, token, internal_ok=True)

    async def delete(self) -> None:
        vault = await self._vault()
        if vault is not None:
            await vault.delete(TOKEN_NAME, internal_ok=True)


class BotService:
    def __init__(
        self,
        *,
        accounts: AccountService,
        tokens: TokenStore,
        api_factory: BotApiFactory,
        tasks: TaskSupervisor,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
        rng: Callable[[], float] = random.random,
    ) -> None:
        self._accounts = accounts
        self._tokens = tokens
        self._factory = api_factory
        self._tasks = tasks
        self._sleep = sleep
        self._rng = rng
        self._state = BotState.OFF
        self._username: str | None = None
        self._error: str | None = None
        self._token: str | None = None
        self._api: BotApi | None = None
        self._task: asyncio.Task[None] | None = None
        accounts.attach_channel(self)

    # --- what the rest of the application sees ---

    @property
    def available(self) -> bool:
        """Whether messages can be sent now (the Account page and the Users page ask)."""
        return self._state is BotState.RUNNING

    @property
    def username(self) -> str | None:
        return self._username

    def status(self) -> BotStatus:
        return BotStatus(self._state, self._username, self._error, self._token is not None)

    def start_url(self, code: str) -> str | None:
        """The address that opens the bot with a code, if the bot is working."""
        if not self.available or not self._username:
            return None
        return f"https://t.me/{self._username}?start={code}"

    # --- the Settings page (admin) ---

    async def start(self) -> None:
        """At application start: run the bot if a token is stored. Never waits for Telegram."""
        try:
            token = await self._tokens.get()
        except VaultError:
            self._state = BotState.ERROR
            self._error = "The stored bot token cannot be read: check SECRET_KEY in backend/.env."
            log.warning("bot_token_unreadable")
            return
        if token is None:
            self._state = BotState.OFF
            return
        self._launch(token)

    async def set_token(self, token: str) -> BotStatus:
        """Check the token with Telegram, store it (encrypted) and run the bot with it."""
        token = token.strip()
        if not token_looks_valid(token):
            raise InvalidBotTokenError(
                "That does not look like a bot token. It looks like 123456789:AAH... "
                "(from @BotFather)."
            )
        api = self._factory(token)
        try:
            identity = await api.get_me()
        except BotApiError as exc:
            await api.aclose()
            if exc.kind == "unauthorized":
                raise BotTokenRefusedError("Telegram does not accept this bot token.") from None
            raise BotUnreachableError(
                "Telegram could not be reached to check the token. Try again in a moment."
            ) from None
        try:
            await self._tokens.put(token)
        except BaseException:
            await api.aclose()
            raise
        await self._stop()
        self._launch(token, api=api, username=identity.username)
        log.info("bot_token_stored", bot=identity.username)
        return self.status()

    async def remove_token(self) -> BotStatus:
        await self._tokens.delete()
        await self._stop()
        self._state = BotState.OFF
        self._username = None
        self._error = None
        log.info("bot_token_removed")
        return self.status()

    async def stop(self) -> None:
        """At shutdown."""
        await self._stop()

    # --- the channel the account service sends through ---

    async def send(self, chat_id: int, text: str) -> Outcome:
        api = self._api
        if api is None or self._state is not BotState.RUNNING:
            return "failed"
        try:
            await api.send_message(chat_id, text)
        except BotApiError as exc:
            log.warning("bot_send_failed", kind=exc.kind)
            return "blocked" if exc.kind == "blocked" else "failed"
        except Exception:
            log.warning("bot_send_failed", kind="unexpected", exc_info=True)
            return "failed"
        return "sent"

    # --- the loop ---

    def _launch(
        self, token: str, *, api: BotApi | None = None, username: str | None = None
    ) -> None:
        register_secret(token)  # a log line with the token (in an address, say) hides it
        self._token = token
        self._api = api or self._factory(token)
        self._username = username
        self._error = None
        self._state = BotState.RUNNING if username else BotState.STARTING
        self._task = self._tasks.spawn(self._run(self._api, username), name="telegram-bot")

    async def _stop(self) -> None:
        task, api, token = self._task, self._api, self._token
        self._task = self._api = self._token = None
        self._state = BotState.OFF
        if task is not None:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        if api is not None:
            await api.aclose()
        if token is not None:
            forget_secret(token)

    def _fail(self, exc: BotApiError, attempt: int) -> float:
        self._error = str(exc)
        log.warning("bot_api_error", kind=exc.kind)
        return exc.retry_after or backoff_delay(attempt, RETRY, self._rng)

    async def _run(self, api: BotApi, username: str | None) -> None:
        attempt = 0
        try:
            while username is None:  # Telegram has not told us who we are yet
                try:
                    username = (await api.get_me()).username
                except BotApiError as exc:
                    if exc.kind == "unauthorized":
                        self._reject()
                        return
                    await self._sleep(self._fail(exc, attempt))
                    attempt += 1
            self._username, self._state, self._error = username, BotState.RUNNING, None
            offset: int | None = None
            attempt = 0
            while True:
                try:
                    updates = await api.get_updates(offset, POLL_SECONDS)
                except asyncio.CancelledError:
                    raise
                except BotApiError as exc:
                    if exc.kind == "unauthorized":
                        self._reject()
                        return
                    await self._sleep(self._fail(exc, attempt))
                    attempt += 1
                    continue
                except Exception:
                    log.warning("bot_loop_error", exc_info=True)
                    self._error = "An unexpected error; see the log."
                    await self._sleep(backoff_delay(attempt, RETRY, self._rng))
                    attempt += 1
                    continue
                attempt = 0
                self._error = None
                for update in updates:
                    offset = update.update_id + 1
                    await self._handle(api, update)
        except asyncio.CancelledError:
            raise
        except Exception:
            log.error("bot_loop_crashed", exc_info=True)
            self._state, self._error = BotState.ERROR, "The bot stopped; see the log."

    def _reject(self) -> None:
        self._state = BotState.ERROR
        self._error = "Telegram no longer accepts the bot token. Type a new one."
        log.warning("bot_token_rejected")

    # --- what people write to the bot ---

    async def _handle(self, api: BotApi, update: BotUpdate) -> None:
        """One message. Groups, channels, edits and anything that is not text are ignored."""
        if update.chat_id is None or update.chat_type != "private" or update.text is None:
            return
        try:
            await self._accounts.chat_seen(update.chat_id)
            reply = await self._reply(update)
            await api.send_message(update.chat_id, reply)
        except BotApiError as exc:
            log.warning("bot_reply_failed", kind=exc.kind)
        except Exception:
            log.warning("bot_handler_error", exc_info=True)

    async def _reply(self, update: BotUpdate) -> str:
        chat_id, text = update.chat_id, update.text
        if chat_id is None or text is None:
            return OTHER
        command, _, payload = text.strip().partition(" ")
        command = command.split("@")[0].lower()  # "/start@my_bot" is how groups address a bot
        if command != "/start":
            return OTHER
        if not payload.strip():
            return WELCOME
        result = await self._accounts.start_with_code(
            payload.strip(), chat_id=chat_id, name=update.username
        )
        return _start_text(result)


def _start_text(result: StartResult) -> str:
    if result.kind == "invite" and result.url:
        until = f", until {result.expires_at:%Y-%m-%d %H:%M} UTC" if result.expires_at else ""
        return (
            "You are invited to Quotex Trade Engine.\n\n"
            f"Open this link to choose a username and a password. It works once{until}:\n"
            f"{result.url}"
        )
    if result.kind == "connect":
        return (
            f"Connected to the account {result.username}. I will send your password links and "
            "account notices here."
        )
    if result.kind == "taken":
        return TAKEN
    return INVALID
