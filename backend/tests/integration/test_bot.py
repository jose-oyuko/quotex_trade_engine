"""The Telegram bot that sends the links (Phase 37, decision D-88), against a fake Bot API.

Nothing here touches Telegram. `FakeBotApi` plays Telegram: a test makes somebody write to the bot
(`say`) and reads what the bot sent (`sent`). The people are the owner's client and `visitor()`
browsers, as in test_people.py.
"""

from __future__ import annotations

import asyncio
import logging
import sqlite3
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import httpx
import pytest

from app.domain.enums import LinkKind
from app.services.bot import INVALID, OTHER, TAKEN, WELCOME
from app.telegram import BotApiError, FakeBotApi, token_looks_valid
from app.vault.crypto import generate_key
from tests.api_support import BASE_URL, ApiRig, running_api
from tests.factories import OWNER_ID

API = "/api/v1"
KEY = generate_key()
TOKEN = "123456789:AAH-the_secret_token_of_the_test_bot_x"
BOB = "bob"
BOB_PASSWORD = "bobs own choice"
ORIGIN = "http://127.0.0.1"  # where the test client reaches the application
BOB_CHAT = 7001


def visitor(rig: ApiRig, octet: int = 1, host: str | None = None) -> httpx.AsyncClient:
    transport = httpx.ASGITransport(
        app=rig.app, raise_app_exceptions=False, client=(f"198.51.100.{octet}", 5000 + octet)
    )
    headers = {"Host": host} if host else {}
    return httpx.AsyncClient(transport=transport, base_url=BASE_URL, headers=headers)


@asynccontextmanager
async def using(*clients: httpx.AsyncClient) -> AsyncIterator[None]:
    """Browsers that are already in use (a person's, after they accepted an invitation): closed at
    the end. (`async with client` would open them a second time.)"""
    try:
        yield
    finally:
        for client in clients:
            await client.aclose()


def secret_of(url: str) -> str:
    assert "#" in url or "start=" in url, url
    return url.split("#", 1)[1] if "#" in url else url.split("start=", 1)[1]


class Bot:
    """The rig for one test: the application with a bot, and the fake Telegram behind it."""

    def __init__(self, rig: ApiRig, fake: FakeBotApi) -> None:
        self.rig = rig
        self.fake = fake

    @property
    def client(self) -> httpx.AsyncClient:
        return self.rig.client

    async def turn_on(self, token: str = TOKEN) -> dict[str, Any]:
        response = await self.client.put(f"{API}/bot/token", json={"token": token})
        assert response.status_code == 200, response.text
        body: dict[str, Any] = response.json()
        assert body["state"] == "running"
        return body

    async def wait_for(self, check: Callable[[], bool], what: str = "something") -> None:
        for _ in range(500):
            if check():
                return
            await asyncio.sleep(0.01)
        raise AssertionError(f"timed out waiting for {what}")

    async def wait_for_async(self, check: Callable[[], Awaitable[bool]], what: str) -> None:
        for _ in range(500):
            if await check():
                return
            await asyncio.sleep(0.01)
        raise AssertionError(f"timed out waiting for {what}")

    async def says(self, text: str, chat_id: int = BOB_CHAT, **kwargs: Any) -> str:
        """Somebody writes to the bot; returns what the bot answers them."""
        before = len(self.fake.texts_to(chat_id))
        self.fake.say(text, chat_id=chat_id, **kwargs)
        await self.wait_for(
            lambda: len(self.fake.texts_to(chat_id)) > before, f"a reply to {text!r}"
        )
        return self.fake.texts_to(chat_id)[-1]

    async def invite(self, **body: Any) -> dict[str, Any]:
        response = await self.client.post(f"{API}/invitations", json={"note": "bob", **body})
        assert response.status_code == 201, response.text
        made: dict[str, Any] = response.json()
        return made

    async def people(self) -> list[dict[str, Any]]:
        listed: list[dict[str, Any]] = (await self.client.get(f"{API}/users")).json()["people"]
        return listed

    async def person(self, name: str = BOB) -> dict[str, Any]:
        return next(p for p in await self.people() if p["username"] == name)

    async def requests(self) -> list[dict[str, Any]]:
        listed: list[dict[str, Any]] = (await self.client.get(f"{API}/users")).json()["requests"]
        return listed

    async def make_person(
        self, name: str = BOB, chat_id: int | None = BOB_CHAT, octet: int = 1
    ) -> httpx.AsyncClient:
        """An account made by invitation; connected to Telegram through the bot when `chat_id`."""
        made = await self.invite()
        secret = secret_of(made["url"])
        browser = visitor(self.rig, octet)
        if chat_id is not None:
            assert "/invite#" in await self.says(f"/start {secret}", chat_id)
        accepted = await browser.post(
            f"{API}/auth/invitation/accept",
            json={"secret": secret, "username": name, "password": BOB_PASSWORD},
        )
        assert accepted.status_code == 201, accepted.text
        return browser


@asynccontextmanager
async def bot_api(tmp_path: Path, **settings: Any) -> AsyncIterator[Bot]:
    fake = FakeBotApi("-", valid_token=TOKEN)

    def factory(token: str) -> FakeBotApi:
        fake.token = token
        return fake

    async with running_api(tmp_path, secret_key=KEY, bot_api=factory, **settings) as rig:
        yield Bot(rig, fake)


@pytest.fixture
async def bot(tmp_path: Path) -> AsyncIterator[Bot]:
    async with bot_api(tmp_path) as running:
        yield running


# --- the bot is off until the admin gives it a token ---


async def test_with_no_token_the_bot_is_off_and_nothing_else_changes(bot: Bot) -> None:
    status = (await bot.client.get(f"{API}/bot")).json()
    assert status == {"state": "off", "username": None, "error": None, "token_set": False}
    made = await bot.invite()
    assert made["telegram_url"] is None and "/invite#" in made["url"]
    mine = (await bot.client.get(f"{API}/account/telegram")).json()
    assert mine["available"] is False and mine["connected"] is False
    connect = await bot.client.post(f"{API}/account/telegram/connect")
    assert connect.status_code == 503 and connect.json()["error"]["code"] == "bot_unavailable"
    assert bot.fake.calls == {"get_me": 0, "get_updates": 0, "send_message": 0}


async def test_forgot_password_still_goes_to_the_admin_when_the_bot_is_off(bot: Bot) -> None:
    browser = await bot.make_person(chat_id=None)
    async with visitor(bot.rig, 9) as stranger:
        answer = await stranger.post(f"{API}/auth/forgot", json={"username": BOB})
    assert answer.status_code == 200
    assert [r["username"] for r in await bot.requests()] == [BOB]
    await browser.aclose()


# --- the token ---


async def test_a_token_that_is_not_shaped_like_one_is_refused_before_telegram_is_asked(
    bot: Bot,
) -> None:
    for bad in ("hello", "123:short", "abc:" + "x" * 40, "12345:" + "x" * 29, " "):
        response = await bot.client.put(f"{API}/bot/token", json={"token": bad})
        assert response.status_code == 422, bad
        assert response.json()["error"]["code"] == "invalid_bot_token"
    assert bot.fake.calls["get_me"] == 0
    assert token_looks_valid(TOKEN)


async def test_a_token_telegram_refuses_is_not_stored(bot: Bot) -> None:
    wrong = "987654321:AAH-another_token_that_telegram_refuses_xx"
    response = await bot.client.put(f"{API}/bot/token", json={"token": wrong})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "bot_token_refused"
    assert (await bot.client.get(f"{API}/bot")).json()["token_set"] is False
    assert wrong not in response.text


async def test_telegram_being_unreachable_is_said_and_nothing_is_stored(bot: Bot) -> None:
    bot.fake.fail("get_me", BotApiError("network", "Could not reach Telegram (ConnectError)."))
    response = await bot.client.put(f"{API}/bot/token", json={"token": TOKEN})
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "telegram_unreachable"
    assert (await bot.client.get(f"{API}/bot")).json()["token_set"] is False


async def test_the_token_is_stored_encrypted_and_never_comes_back(bot: Bot) -> None:
    status = await bot.turn_on()
    assert status["username"] == "test_bot" and status["token_set"] is True
    with sqlite3.connect(bot.rig.settings.database_path) as db:
        rows = db.execute("SELECT user_id, name, ciphertext FROM secrets").fetchall()
    stored = [r for r in rows if r[1] == "telegram_bot_token"]
    assert [r[0] for r in stored] == [OWNER_ID]  # the admin's, and nobody else can read it
    assert TOKEN not in str(stored)
    for path in ("/bot", "/secrets", "/settings"):
        assert TOKEN not in (await bot.client.get(f"{API}{path}")).text
    names = [i["name"] for i in (await bot.client.get(f"{API}/secrets")).json()["items"]]
    assert "telegram_bot_token" not in names  # the generic secrets API cannot touch it
    put = await bot.client.put(f"{API}/secrets/telegram_bot_token", json={"value": "x" * 40})
    assert put.status_code == 404


async def test_the_bot_starts_by_itself_with_the_stored_token_and_turns_off_on_request(
    bot: Bot,
) -> None:
    await bot.turn_on()
    service = bot.rig.app.state.bot
    await service.stop()
    assert service.available is False  # stopped; the stored token is still there
    await service.start()  # does not wait for Telegram
    await bot.wait_for(lambda: service.available, "the bot to come up")
    assert service.username == "test_bot"
    removed = (await bot.client.delete(f"{API}/bot/token")).json()
    assert removed == {"state": "off", "username": None, "error": None, "token_set": False}
    assert not service.available
    with sqlite3.connect(bot.rig.settings.database_path) as db:
        assert db.execute(
            "SELECT COUNT(*) FROM secrets WHERE name = 'telegram_bot_token'"
        ).fetchone() == (0,)


# --- an invitation opened in the bot ---


async def test_the_invitation_also_comes_as_a_link_that_opens_the_bot(bot: Bot) -> None:
    await bot.turn_on()
    made = await bot.invite()
    secret = secret_of(made["url"])
    assert made["telegram_url"] == f"https://t.me/test_bot?start={secret}"
    assert made["url"] == f"{ORIGIN}/invite#{secret}"


async def test_start_with_a_valid_code_replies_with_the_sign_up_link_and_remembers_the_chat(
    bot: Bot,
) -> None:
    await bot.turn_on()
    made = await bot.invite()
    secret = secret_of(made["url"])
    reply = await bot.says(f"/start {secret}", BOB_CHAT, username="bob_tg")
    assert f"{ORIGIN}/invite#{secret}" in reply
    assert "works once" in reply

    # nothing exists yet but the invitation, which now knows the chat
    assert [p["username"] for p in await bot.people()] == ["owner"]

    browser = visitor(bot.rig)
    async with using(browser):
        accepted = await browser.post(
            f"{API}/auth/invitation/accept",
            json={"secret": secret, "username": BOB, "password": BOB_PASSWORD},
        )
        assert accepted.status_code == 201, accepted.text
    bob = await bot.person()
    assert bob["telegram_connected"] is True and bob["telegram_blocked"] is False
    assert bob["telegram_username"] == "bob_tg"  # from Telegram, not typed in


async def test_pressing_start_again_gives_the_same_person_their_link_again(bot: Bot) -> None:
    await bot.turn_on()
    secret = secret_of((await bot.invite())["url"])
    first = await bot.says(f"/start {secret}")
    second = await bot.says(f"/start {secret}")
    assert first == second and secret in second


async def test_somebody_else_pressing_start_on_an_opened_invitation_learns_nothing(
    bot: Bot,
) -> None:
    await bot.turn_on()
    secret = secret_of((await bot.invite())["url"])
    await bot.says(f"/start {secret}", BOB_CHAT)
    stranger = await bot.says(f"/start {secret}", 8002)
    assert stranger == INVALID and secret not in stranger


async def test_no_code_that_is_not_valid_stores_anything_and_all_get_the_same_reply(
    bot: Bot,
) -> None:
    await bot.turn_on()
    used = secret_of((await bot.invite())["url"])
    async with visitor(bot.rig, 3) as someone:
        await someone.post(
            f"{API}/auth/invitation/accept",
            json={"secret": used, "username": "carol", "password": "x"},
        )
    cancelled_link = await bot.invite()
    cancelled = secret_of(cancelled_link["url"])
    await bot.client.post(f"{API}/links/{cancelled_link['link']['id']}/cancel")
    expired_link = await bot.invite()
    expired = secret_of(expired_link["url"])
    with sqlite3.connect(bot.rig.settings.database_path) as db:
        db.execute(
            "UPDATE account_links SET expires_at = '2020-01-01 00:00:00' WHERE id = ?",
            (expired_link["link"]["id"],),
        )
    bob = await bot.make_person(chat_id=None, octet=4)
    bob_id = (await bot.person())["id"]
    reset = await bot.client.post(f"{API}/users/{bob_id}/reset-link")
    reset_secret = secret_of(reset.json()["url"])

    replies = {
        await bot.says(f"/start {code}", 8000 + n)
        for n, code in enumerate(
            ["made-up-code", used, cancelled, expired, reset_secret, "x" * 500]
        )
    }
    assert replies == {INVALID}
    with sqlite3.connect(bot.rig.settings.database_path) as db:
        assert db.execute(
            "SELECT COUNT(*) FROM users WHERE telegram_chat_id IS NOT NULL"
        ).fetchone() == (0,)
        assert db.execute(
            "SELECT COUNT(*) FROM account_links WHERE telegram_chat_id IS NOT NULL"
        ).fetchone() == (0,)
    await bob.aclose()


# --- Connect Telegram on the Account page ---


async def test_connect_telegram_from_the_account_page(bot: Bot) -> None:
    await bot.turn_on()
    browser = await bot.make_person(chat_id=None)
    async with using(browser):
        before = (await browser.get(f"{API}/account/telegram")).json()
        assert before == {
            "available": True,
            "bot_username": "test_bot",
            "connected": False,
            "blocked": False,
            "telegram_username": None,
        }
        made = (await browser.post(f"{API}/account/telegram/connect")).json()
        assert made["url"].startswith("https://t.me/test_bot?start=")
        code = secret_of(made["url"])

        reply = await bot.says(f"/start {code}", BOB_CHAT, username="bob_tg")
        assert reply.startswith("Connected to the account bob")
        after = (await browser.get(f"{API}/account/telegram")).json()
        assert after["connected"] is True and after["telegram_username"] == "bob_tg"

        again = await bot.says(f"/start {code}", 8123)  # the code worked once
        assert again == INVALID

        gone = (await browser.delete(f"{API}/account/telegram")).json()
        assert gone["connected"] is False
        assert (await bot.person())["telegram_connected"] is False


async def test_a_newer_connect_code_cancels_the_older_one_and_a_code_expires(bot: Bot) -> None:
    await bot.turn_on()
    browser = await bot.make_person(chat_id=None)
    async with using(browser):
        old = secret_of((await browser.post(f"{API}/account/telegram/connect")).json()["url"])
        new = secret_of((await browser.post(f"{API}/account/telegram/connect")).json()["url"])
        assert await bot.says(f"/start {old}") == INVALID
        with sqlite3.connect(bot.rig.settings.database_path) as db:
            db.execute(
                "UPDATE account_links SET expires_at = '2020-01-01 00:00:00' WHERE kind = 'connect'"
            )
        assert await bot.says(f"/start {new}") == INVALID
        assert (await bot.person())["telegram_connected"] is False


async def test_one_telegram_cannot_be_connected_to_two_accounts(bot: Bot) -> None:
    await bot.turn_on()
    bob = await bot.make_person(name=BOB, chat_id=BOB_CHAT, octet=1)
    carol = await bot.make_person(name="carol", chat_id=None, octet=2)
    async with using(bob, carol):
        code = secret_of((await carol.post(f"{API}/account/telegram/connect")).json()["url"])
        assert await bot.says(f"/start {code}", BOB_CHAT) == TAKEN
        assert (await bot.person("carol"))["telegram_connected"] is False
        assert (await bot.person(BOB))["telegram_connected"] is True


async def test_the_owner_can_connect_their_own_telegram_too(bot: Bot) -> None:
    await bot.turn_on()
    code = secret_of((await bot.client.post(f"{API}/account/telegram/connect")).json()["url"])
    assert (await bot.says(f"/start {code}", 9100)).startswith("Connected to the account owner")
    assert (await bot.person("owner"))["telegram_connected"] is True


# --- "Forgot password?" ---


async def test_forgot_password_sends_the_link_to_a_connected_account_and_answers_everyone_alike(
    bot: Bot,
) -> None:
    await bot.turn_on()
    connected = await bot.make_person(BOB, BOB_CHAT, octet=1)
    unconnected = await bot.make_person("carol", None, octet=2)
    async with using(connected, unconnected):
        answers = []
        for octet, name in ((10, BOB), (11, "carol"), (12, "nobody-at-all")):
            async with visitor(bot.rig, octet) as stranger:
                response = await stranger.post(f"{API}/auth/forgot", json={"username": name})
                answers.append((response.status_code, response.json()))
        assert len(answers) == 3 and answers[0] == answers[1] == answers[2]

        await bot.wait_for(lambda: any("/reset#" in t for t in bot.fake.texts_to(BOB_CHAT)), "link")
        text = next(t for t in bot.fake.texts_to(BOB_CHAT) if "/reset#" in t)
        assert f"{ORIGIN}/reset#" in text and "ignore this message" in text
        # the one without Telegram became a request for the admin; the connected one did not
        assert [r["username"] for r in await bot.requests()] == ["carol"]

        secret = text.split("/reset#", 1)[1].split()[0]
        async with visitor(bot.rig, 13) as browser:
            used = await browser.post(
                f"{API}/auth/reset/use", json={"secret": secret, "password": "fresh"}
            )
            assert used.status_code == 200, used.text


async def test_the_hourly_limit_per_account_holds(bot: Bot) -> None:
    await bot.turn_on()
    browser = await bot.make_person(BOB, BOB_CHAT)
    async with using(browser):
        for octet in range(20, 24):  # four asks at once, from four addresses
            async with visitor(bot.rig, octet) as stranger:
                assert (
                    await stranger.post(f"{API}/auth/forgot", json={"username": BOB})
                ).status_code == 200
        await bot.wait_for_async(
            lambda: _requests_include(bot, BOB), "the fourth ask to reach the admin"
        )
        await bot.wait_for(
            lambda: len([t for t in bot.fake.texts_to(BOB_CHAT) if "/reset#" in t]) >= 3,
            "three links",
        )
        await asyncio.sleep(0.1)  # time for a fourth, if one were wrongly sent
        links = [t for t in bot.fake.texts_to(BOB_CHAT) if "/reset#" in t]
        assert len(links) == 3  # the fourth is for the admin to answer


async def _requests_include(bot: Bot, name: str) -> bool:
    return name in [r["username"] for r in await bot.requests()]


async def test_a_failed_send_falls_back_to_the_admin_and_leaves_no_usable_link(bot: Bot) -> None:
    await bot.turn_on()
    browser = await bot.make_person(BOB, BOB_CHAT)
    async with using(browser):
        bot.fake.blocked_chats.add(BOB_CHAT)  # they blocked the bot
        async with visitor(bot.rig, 30) as stranger:
            await stranger.post(f"{API}/auth/forgot", json={"username": BOB})
        await bot.wait_for_async(lambda: _requests_include(bot, BOB), "the admin's request")
        assert (await bot.person())["telegram_blocked"] is True
        links = (await bot.client.get(f"{API}/links", params={"kind": "reset"})).json()["items"]
        assert [lk["state"] for lk in links] == ["cancelled"]
        # when they write to the bot again, it is no longer "blocked"
        bot.fake.blocked_chats.clear()
        await bot.says("hello")
        assert (await bot.person())["telegram_blocked"] is False


async def test_a_host_header_nobody_vouches_for_never_decides_where_the_link_points(
    tmp_path: Path,
) -> None:
    async with bot_api(tmp_path, allow_public_bind=True) as bot:
        await bot.turn_on()
        browser = await bot.make_person(BOB, BOB_CHAT)
        async with using(browser), visitor(bot.rig, 40, host="evil.example") as stranger:
            response = await stranger.post(f"{API}/auth/forgot", json={"username": BOB})
            assert response.status_code == 200
        await bot.wait_for_async(lambda: _requests_include(bot, BOB), "the admin's request")
        assert not any("/reset#" in t for t in bot.fake.texts_to(BOB_CHAT))
        assert not any("evil.example" in t for _, t in bot.fake.sent)


async def test_a_public_name_is_the_address_in_the_link(tmp_path: Path) -> None:
    async with bot_api(
        tmp_path, public_hosts="qte.example.org", trusted_proxy="10.213.33.10"
    ) as bot:
        await bot.turn_on()
        browser = await bot.make_person(BOB, BOB_CHAT)
        async with using(browser), visitor(bot.rig, 41, host="qte.example.org") as stranger:
            await stranger.post(f"{API}/auth/forgot", json={"username": BOB})
        await bot.wait_for(lambda: any("/reset#" in t for t in bot.fake.texts_to(BOB_CHAT)), "link")
        text = next(t for t in bot.fake.texts_to(BOB_CHAT) if "/reset#" in t)
        assert "https://qte.example.org/reset#" in text


# --- the admin's "Send by Telegram" ---


async def test_the_admin_sends_a_reset_link_by_telegram_and_never_sees_it(bot: Bot) -> None:
    await bot.turn_on()
    browser = await bot.make_person(BOB, BOB_CHAT)
    async with using(browser):
        bob_id = (await bot.person())["id"]
        sent = await bot.client.post(f"{API}/users/{bob_id}/reset-link/send")
        assert sent.status_code == 200, sent.text
        assert sent.json()["outcome"] == "sent"
        text = next(t for t in bot.fake.texts_to(BOB_CHAT) if "/reset#" in t)
        secret = text.split("/reset#", 1)[1].split()[0]
        assert secret not in sent.text  # the admin is not told the secret
        used = await browser.post(
            f"{API}/auth/reset/use", json={"secret": secret, "password": "fresh"}
        )
        assert used.status_code == 200


@pytest.mark.parametrize("connected", [True, False])
async def test_a_send_that_cannot_happen_says_why_and_leaves_nothing_behind(
    bot: Bot, connected: bool
) -> None:
    await bot.turn_on()
    browser = await bot.make_person(BOB, BOB_CHAT if connected else None)
    async with using(browser):
        bob_id = (await bot.person())["id"]
        if connected:
            bot.fake.blocked_chats.add(BOB_CHAT)
        sent = (await bot.client.post(f"{API}/users/{bob_id}/reset-link/send")).json()
        assert sent["outcome"] == ("blocked" if connected else "not_connected")
        links = (await bot.client.get(f"{API}/links", params={"kind": "reset"})).json()["items"]
        assert all(lk["state"] != "pending" for lk in links)
        assert (await bot.person())["telegram_blocked"] is connected


async def test_the_admin_cannot_be_sent_a_reset_link_and_the_bot_off_says_so(bot: Bot) -> None:
    refused = await bot.client.post(f"{API}/users/{OWNER_ID}/reset-link/send")
    assert refused.status_code == 409 and refused.json()["error"]["code"] == "cannot_change_admin"
    browser = await bot.make_person(BOB, None)
    async with using(browser):
        bob_id = (await bot.person())["id"]
        off = await bot.client.post(f"{API}/users/{bob_id}/reset-link/send")
        assert off.json()["outcome"] == "unavailable"


# --- notices ---


async def test_deactivating_and_reactivating_tell_a_connected_person_and_nobody_else(
    bot: Bot,
) -> None:
    await bot.turn_on()
    connected = await bot.make_person(BOB, BOB_CHAT, octet=1)
    unconnected = await bot.make_person("carol", None, octet=2)
    async with using(connected, unconnected):
        bob_id = (await bot.person())["id"]
        carol_id = (await bot.person("carol"))["id"]
        sent_before = len(bot.fake.sent)
        await bot.client.post(f"{API}/users/{bob_id}/deactivate")
        await bot.client.post(f"{API}/users/{carol_id}/deactivate")
        await bot.wait_for(
            lambda: any("deactivated" in t for t in bot.fake.texts_to(BOB_CHAT)), "the notice"
        )
        await bot.client.post(f"{API}/users/{bob_id}/reactivate")
        await bot.wait_for(
            lambda: any("active again" in t for t in bot.fake.texts_to(BOB_CHAT)), "the notice"
        )
        new = bot.fake.sent[sent_before:]
        assert {chat for chat, _ in new} == {BOB_CHAT}  # nobody else was written to


# --- what the bot says ---


async def test_the_bot_sends_account_messages_only_and_ignores_groups(bot: Bot) -> None:
    await bot.turn_on()
    assert await bot.says("/start") == WELCOME
    assert await bot.says("what is my balance?") == OTHER
    assert await bot.says("/trades") == OTHER
    before = len(bot.fake.sent)
    bot.fake.say("/start whatever", chat_id=-100200, chat_type="group")
    bot.fake.say(None)  # a photo, a sticker...
    bot.fake.other_update()  # an edit or a join
    marker = await bot.says("hello", 5555)  # processed after the three above
    assert marker == OTHER
    assert len(bot.fake.sent) == before + 1  # only the reply to "hello"
    for _, text in bot.fake.sent:
        assert "trade" not in text.lower().replace("trade engine", "") or text in {OTHER, WELCOME}


async def test_start_with_the_bot_name_added_works_like_start(bot: Bot) -> None:
    await bot.turn_on()
    secret = secret_of((await bot.invite())["url"])
    assert "/invite#" in await bot.says(f"/start@test_bot {secret}")


# --- the loop never stops the application ---


async def test_telegram_errors_make_the_loop_wait_and_try_again_and_never_end_it(
    bot: Bot,
) -> None:
    waits: list[float] = []

    async def no_wait(seconds: float) -> None:
        waits.append(seconds)
        await asyncio.sleep(0)

    service = bot.rig.app.state.bot
    service._sleep = no_wait
    bot.fake.fail(
        "get_updates",
        BotApiError("network", "Could not reach Telegram (ConnectError)."),
        BotApiError("rate_limited", "Telegram asked the bot to slow down.", retry_after=7),
        BotApiError("other", "Telegram answered 500"),
    )
    await bot.turn_on()
    await bot.wait_for(lambda: len(waits) >= 3, "three waits")
    assert waits[1] == 7  # the wait Telegram asked for
    assert waits[2] > waits[0] * 1.5  # the others grow
    assert service.available  # still on, and working again:
    assert "/invite#" in await bot.says(f"/start {secret_of((await bot.invite())['url'])}")
    assert (await bot.client.get(f"{API}/health")).status_code == 200


async def test_a_token_telegram_stops_accepting_turns_the_bot_off_with_a_message(bot: Bot) -> None:
    await bot.turn_on()
    bot.fake.fail(
        "get_updates", BotApiError("unauthorized", "Telegram does not accept this token.")
    )
    bot.fake.say("anything")
    await bot.wait_for(
        lambda: bot.rig.app.state.bot.status().state.value == "error", "the error state"
    )
    status = (await bot.client.get(f"{API}/bot")).json()
    assert status["state"] == "error" and "no longer accepts" in status["error"]
    assert (await bot.client.get(f"{API}/health")).status_code == 200


async def test_a_bad_message_handler_does_not_end_the_loop(bot: Bot) -> None:
    await bot.turn_on()
    service = bot.rig.app.state.bot
    real = service._accounts.start_with_code
    calls = 0

    async def explode(*args: Any, **kwargs: Any) -> Any:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise RuntimeError("a bug")
        return await real(*args, **kwargs)

    service._accounts.start_with_code = explode
    bot.fake.say("/start whatever", chat_id=6100)
    secret = secret_of((await bot.invite())["url"])
    assert "/invite#" in await bot.says(f"/start {secret}", 6101)


# --- secrets in logs ---


async def test_the_token_and_the_codes_appear_in_no_log(
    bot: Bot, caplog: pytest.LogCaptureFixture, capsys: pytest.CaptureFixture[str]
) -> None:
    caplog.set_level(logging.DEBUG)
    await bot.turn_on()
    made = await bot.invite()
    secret = secret_of(made["url"])
    await bot.says(f"/start {secret}")
    browser = await bot.make_person("carol", 9300, octet=5)
    code = secret_of((await browser.post(f"{API}/account/telegram/connect")).json()["url"])
    await bot.says(f"/start {code}", 9301)
    bot.fake.fail("get_updates", BotApiError("network", f"Could not reach https://x/bot{TOKEN}/y"))
    bot.fake.say("hello", chat_id=9302)
    await asyncio.sleep(0.1)
    async with using(browser):
        pass
    seen = caplog.text + capsys.readouterr().out + capsys.readouterr().err
    assert TOKEN not in seen
    assert secret not in seen and code not in seen
    assert "bot_token_stored" in seen  # but the events themselves are logged


async def test_the_installation_log_hides_a_token_registered_while_it_runs() -> None:
    from app.core.logging import forget_secret, redactor, register_secret

    process = redactor(())
    register_secret(TOKEN)
    try:
        scrubbed = process(None, "info", {"event": f"calling /bot{TOKEN}/getMe", "n": [TOKEN]})
    finally:
        forget_secret(TOKEN)
    assert TOKEN not in str(scrubbed)
    after = process(None, "info", {"event": f"calling /bot{TOKEN}/getMe"})
    assert TOKEN in str(after)  # forgotten: it is not hidden any more


# --- the model of a link kind ---


def test_a_connect_code_is_a_kind_of_link_of_its_own() -> None:
    assert LinkKind.CONNECT.value == "connect"
