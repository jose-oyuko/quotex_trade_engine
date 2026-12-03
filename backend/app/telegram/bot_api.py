"""Telegram's Bot API (Phase 37, decision D-88): the one place that makes HTTP calls to it.

A bot is a different thing from the Telethon login that reads signal groups: it has its own token
(made with @BotFather), speaks over plain HTTPS, and can write only to people who pressed Start in
it. The application calls out to Telegram (long polling); nothing calls in, so no port is opened.

The token is part of every address (`/bot<token>/method`), so this module never logs an address,
never uses `raise_for_status` (its message contains the address) and turns every failure into a
`BotApiError` that holds a short, token-free description.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Literal, Protocol

import httpx

API_ROOT = "https://api.telegram.org"

type ErrorKind = Literal["unauthorized", "blocked", "rate_limited", "conflict", "network", "other"]


class BotApiError(Exception):
    """A call to the Bot API failed. `kind` says what to do about it; the text never holds the
    token or the address."""

    def __init__(self, kind: ErrorKind, message: str, *, retry_after: float | None = None) -> None:
        super().__init__(message)
        self.kind: ErrorKind = kind
        self.retry_after = retry_after


@dataclass(slots=True, frozen=True)
class BotIdentity:
    id: int
    username: str


@dataclass(slots=True, frozen=True)
class BotUpdate:
    """One thing that happened to the bot. Only private text messages carry anything we use; the
    rest (edits, group joins, ...) arrive with `chat_id=None` so the loop can still move past
    them."""

    update_id: int
    chat_id: int | None = None
    chat_type: str | None = None
    username: str | None = None  # the sender's @name, without the @
    text: str | None = None


class BotApi(Protocol):
    async def get_me(self) -> BotIdentity: ...

    async def get_updates(self, offset: int | None, timeout_s: int) -> list[BotUpdate]: ...

    async def send_message(self, chat_id: int, text: str) -> None: ...

    async def aclose(self) -> None: ...


type BotApiFactory = Callable[[str], BotApi]


def token_looks_valid(token: str) -> bool:
    """`<digits>:<30+ letters, digits, - or _>`: a typo is caught before Telegram is asked."""
    head, sep, tail = token.partition(":")
    return (
        bool(sep)
        and head.isdigit()
        and len(tail) >= 30
        and all(c.isalnum() or c in "-_" for c in tail)
    )


def _failure(status: int, body: dict[str, Any]) -> BotApiError:
    code = int(body.get("error_code") or status)
    description = str(body.get("description") or "no reason given")
    retry = body.get("parameters", {}).get("retry_after") if isinstance(body, dict) else None
    if code == 401:
        return BotApiError("unauthorized", "Telegram does not accept this bot token.")
    if code == 429:
        return BotApiError(
            "rate_limited",
            "Telegram asked the bot to slow down.",
            retry_after=float(retry) if retry else 5.0,
        )
    if code == 409:
        return BotApiError(
            "conflict", "Another program is reading this bot's messages (a second copy running?)."
        )
    if code == 403:
        # "bot was blocked by the user", "user is deactivated", "bot can't initiate conversation"
        return BotApiError("blocked", f"Telegram will not deliver to that chat ({description}).")
    return BotApiError("other", f"Telegram answered {code}: {description}")


class HttpBotApi:
    """The real Bot API over HTTPS."""

    def __init__(
        self,
        token: str,
        *,
        root: str = API_ROOT,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._base = f"{root}/bot{token}"
        self._client = httpx.AsyncClient(
            timeout=httpx.Timeout(15.0, connect=10.0), transport=transport
        )

    async def _call(
        self, method: str, params: dict[str, Any], *, timeout_s: float | None = None
    ) -> Any:
        try:
            response = await self._client.post(
                f"{self._base}/{method}",
                json=params,
                timeout=timeout_s if timeout_s is not None else 15.0,
            )
        except httpx.HTTPError as exc:
            # `str(exc)` can hold the address; the class name is enough to diagnose.
            name = type(exc).__name__
            raise BotApiError("network", f"Could not reach Telegram ({name}).") from None
        try:
            body = response.json()
        except ValueError:
            raise BotApiError(
                "other", f"Telegram answered {response.status_code} with something unreadable."
            ) from None
        if not isinstance(body, dict) or not body.get("ok"):
            raise _failure(response.status_code, body if isinstance(body, dict) else {})
        return body.get("result")

    async def get_me(self) -> BotIdentity:
        result = await self._call("getMe", {})
        return BotIdentity(id=int(result["id"]), username=str(result.get("username") or ""))

    async def get_updates(self, offset: int | None, timeout_s: int) -> list[BotUpdate]:
        params: dict[str, Any] = {"timeout": timeout_s, "allowed_updates": ["message"]}
        if offset is not None:
            params["offset"] = offset
        result = await self._call("getUpdates", params, timeout_s=timeout_s + 10)
        updates: list[BotUpdate] = []
        for raw in result or []:
            message = raw.get("message") or {}
            chat = message.get("chat") or {}
            sender = message.get("from") or {}
            text = message.get("text")
            updates.append(
                BotUpdate(
                    update_id=int(raw["update_id"]),
                    chat_id=int(chat["id"]) if "id" in chat else None,
                    chat_type=chat.get("type"),
                    username=sender.get("username"),
                    text=text if isinstance(text, str) else None,
                )
            )
        return updates

    async def send_message(self, chat_id: int, text: str) -> None:
        await self._call(
            "sendMessage",
            {"chat_id": chat_id, "text": text, "disable_web_page_preview": True},
        )

    async def aclose(self) -> None:
        await self._client.aclose()
