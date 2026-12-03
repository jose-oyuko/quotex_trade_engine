"""An in-memory Bot API for tests and demos: no network, no token from Telegram."""

from __future__ import annotations

import asyncio

from app.telegram.bot_api import BotApiError, BotIdentity, BotUpdate


class FakeBotApi:
    """Behaves like `HttpBotApi`; a test pushes messages with `say` and reads `sent`."""

    def __init__(
        self, token: str, *, valid_token: str | None = None, username: str = "test_bot"
    ) -> None:
        self.token = token
        self._valid = valid_token
        self._identity = BotIdentity(id=777, username=username)
        self._queue: asyncio.Queue[BotUpdate] = asyncio.Queue()
        self._next_id = 1000
        self.sent: list[tuple[int, str]] = []
        self.blocked_chats: set[int] = set()
        self.errors: dict[str, list[BotApiError]] = {}  # method -> errors to raise, in turn
        self.calls: dict[str, int] = {"get_me": 0, "get_updates": 0, "send_message": 0}
        self.offsets: list[int | None] = []
        self.closed = False

    # --- test controls ---

    def say(
        self,
        text: str | None,
        *,
        chat_id: int = 5001,
        username: str | None = "alice_tg",
        chat_type: str = "private",
    ) -> None:
        """Somebody writes to the bot."""
        self._next_id += 1
        self._queue.put_nowait(BotUpdate(self._next_id, chat_id, chat_type, username, text))

    def other_update(self) -> None:
        """An update with nothing the bot uses (an edit, a join...)."""
        self._next_id += 1
        self._queue.put_nowait(BotUpdate(self._next_id))

    def fail(self, method: str, *errors: BotApiError) -> None:
        self.errors.setdefault(method, []).extend(errors)

    def texts_to(self, chat_id: int) -> list[str]:
        return [text for chat, text in self.sent if chat == chat_id]

    # --- the API ---

    def _check(self, method: str) -> None:
        self.calls[method] += 1
        if self._valid is not None and self.token != self._valid:
            raise BotApiError("unauthorized", "Telegram does not accept this bot token.")
        if self.errors.get(method):
            raise self.errors[method].pop(0)

    async def get_me(self) -> BotIdentity:
        self._check("get_me")
        return self._identity

    async def get_updates(self, offset: int | None, timeout_s: int) -> list[BotUpdate]:
        self._check("get_updates")
        self.offsets.append(offset)
        first = await self._queue.get()  # long polling: waits until something happens
        updates = [first]
        while not self._queue.empty():
            updates.append(self._queue.get_nowait())
        return updates

    async def send_message(self, chat_id: int, text: str) -> None:
        self._check("send_message")
        if chat_id in self.blocked_chats:
            raise BotApiError("blocked", "Telegram will not deliver to that chat (Forbidden).")
        self.sent.append((chat_id, text))

    async def aclose(self) -> None:
        self.closed = True
