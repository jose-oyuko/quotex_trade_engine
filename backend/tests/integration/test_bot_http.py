"""The bot against a pretend Telegram on a real local socket (Phase 37).

`test_bot.py` uses an in-memory fake. This one runs the real `HttpBotApi`, with real httpx, against
a small HTTP server that answers like the Bot API does, so the addresses, the JSON and the long
polling are the real thing. It is the closest to Telegram that can be had without the owner's bot.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.telegram import HttpBotApi
from app.vault.crypto import generate_key
from tests.api_support import ApiRig, running_api, serve

TOKEN = "123456789:AAH-the_secret_token_of_the_test_bot_x"
KEY = generate_key()
API = "/api/v1"


class PretendTelegram:
    """Answers `getMe`, `getUpdates` and `sendMessage` for one token and keeps what it was asked."""

    def __init__(self) -> None:
        self.app = FastAPI()
        self.queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
        self.sent: list[dict[str, Any]] = []
        self.paths: list[str] = []
        self.blocked: set[int] = set()
        self.next_id = 100

        @self.app.post("/bot{token}/{method}")
        async def call(token: str, method: str, request: Request) -> Any:
            self.paths.append(request.url.path)
            if token != TOKEN:
                return {"ok": False, "error_code": 401, "description": "Unauthorized"}
            body = await request.json() if await request.body() else {}
            if method == "getMe":
                return {"ok": True, "result": {"id": 1, "is_bot": True, "username": "pretend_bot"}}
            if method == "getUpdates":
                updates: list[dict[str, Any]] = []
                try:
                    updates.append(await asyncio.wait_for(self.queue.get(), timeout=0.5))
                    while not self.queue.empty():
                        updates.append(self.queue.get_nowait())
                except TimeoutError:
                    pass
                return {"ok": True, "result": updates}
            if method == "sendMessage":
                if body.get("chat_id") in self.blocked:
                    return JSONResponse(
                        status_code=403,
                        content={
                            "ok": False,
                            "error_code": 403,
                            "description": "Forbidden: bot was blocked by the user",
                        },
                    )
                self.sent.append(body)
                return {"ok": True, "result": {"message_id": len(self.sent)}}
            return {"ok": False, "error_code": 404, "description": "Not Found"}

    def say(self, text: str, chat_id: int = 4242, username: str = "alice_tg") -> None:
        self.next_id += 1
        self.queue.put_nowait(
            {
                "update_id": self.next_id,
                "message": {
                    "chat": {"id": chat_id, "type": "private"},
                    "from": {"id": chat_id, "username": username},
                    "text": text,
                },
            }
        )


@pytest.fixture
async def world(tmp_path: Path) -> AsyncIterator[tuple[ApiRig, PretendTelegram]]:
    telegram = PretendTelegram()
    async with serve(telegram.app) as address:

        def factory(token: str) -> HttpBotApi:
            return HttpBotApi(token, root=f"http://{address}")

        async with running_api(tmp_path, secret_key=KEY, bot_api=factory) as rig:
            yield rig, telegram


async def eventually(check: Any, what: str) -> None:
    for _ in range(500):
        if check():
            return
        await asyncio.sleep(0.02)
    raise AssertionError(f"timed out waiting for {what}")


async def test_a_real_http_conversation_from_token_to_sign_up_link(
    world: tuple[ApiRig, PretendTelegram], caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    rig, telegram = world

    refused = await rig.client.put(
        f"{API}/bot/token", json={"token": "987654321:AAH-another_token_that_is_refused_x1"}
    )
    assert refused.status_code == 422 and refused.json()["error"]["code"] == "bot_token_refused"

    saved = await rig.client.put(f"{API}/bot/token", json={"token": TOKEN})
    assert saved.status_code == 200 and saved.json()["username"] == "pretend_bot"
    assert any(path.endswith("/getMe") and TOKEN in path for path in telegram.paths)  # real address

    made = (await rig.client.post(f"{API}/invitations", json={"note": "bob"})).json()
    assert made["telegram_url"].startswith("https://t.me/pretend_bot?start=")
    secret = made["url"].split("#", 1)[1]

    telegram.say(f"/start {secret}")
    await eventually(lambda: telegram.sent, "the bot's reply")
    reply = telegram.sent[0]
    assert reply["chat_id"] == 4242
    assert f"/invite#{secret}" in reply["text"]
    assert reply["disable_web_page_preview"] is True
    # the polling loop is really polling (it asked more than once) and confirms what it has read
    await eventually(lambda: sum(p.endswith("/getUpdates") for p in telegram.paths) >= 2, "polling")

    seen = caplog.text
    assert TOKEN not in seen and secret not in seen


async def test_a_chat_that_blocked_the_bot_is_refused_over_http_and_noticed(
    world: tuple[ApiRig, PretendTelegram],
) -> None:
    rig, telegram = world
    assert (await rig.client.put(f"{API}/bot/token", json={"token": TOKEN})).status_code == 200
    made = (await rig.client.post(f"{API}/account/telegram/connect")).json()["url"]
    telegram.say(f"/start {made.split('start=')[1]}", chat_id=777)
    await eventually(lambda: telegram.sent, "the connection")
    assert telegram.sent[0]["text"].startswith("Connected to the account owner")

    telegram.blocked.add(777)  # they block the bot; Telegram answers 403
    mine = (await rig.client.get(f"{API}/users")).json()["people"][0]
    sent = await rig.client.post(f"{API}/users/{mine['id']}/reset-link/send")
    # the owner is the admin: no reset links for them, whatever the channel
    assert sent.status_code == 409
    notice = await rig.app.state.accounts._send(mine["id"], "hello")
    assert notice == "blocked"
    people = (await rig.client.get(f"{API}/users")).json()["people"]
    assert people[0]["telegram_blocked"] is True
    assert (await rig.client.get(f"{API}/health")).status_code == 200
