"""The real Bot API client, against a pretend Telegram (httpx's mock transport): what it sends, how
it reads the answers, and that no error it raises ever holds the token (Phase 37)."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

import httpx
import pytest

from app.telegram import BotApiError, BotUpdate, HttpBotApi, token_looks_valid

TOKEN = "123456789:AAH-the_secret_token_of_the_test_bot_x"


def api_with(handler: Callable[[httpx.Request], httpx.Response]) -> HttpBotApi:
    return HttpBotApi(TOKEN, transport=httpx.MockTransport(handler))


def ok(result: Any) -> httpx.Response:
    return httpx.Response(200, json={"ok": True, "result": result})


def failure(code: int, description: str, **parameters: Any) -> httpx.Response:
    body = {"ok": False, "error_code": code, "description": description}
    if parameters:
        body["parameters"] = parameters
    return httpx.Response(code, json=body)


async def raised(call: Any) -> BotApiError:
    with pytest.raises(BotApiError) as caught:
        await call
    return caught.value


@pytest.mark.parametrize(
    ("token", "valid"),
    [
        (TOKEN, True),
        ("123456789:" + "a" * 30, True),
        ("123456789:" + "a" * 29, False),
        ("abc:" + "a" * 35, False),
        (":" + "a" * 35, False),
        ("123456789" + "a" * 35, False),
        ("123456789:" + "a" * 34 + "!", False),
        ("", False),
    ],
)
def test_what_a_bot_token_looks_like(token: str, valid: bool) -> None:
    assert token_looks_valid(token) is valid


async def test_get_me_asks_the_right_address_and_reads_the_name() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return ok({"id": 42, "is_bot": True, "username": "my_bot"})

    api = api_with(handler)
    identity = await api.get_me()
    await api.aclose()
    assert (identity.id, identity.username) == (42, "my_bot")
    assert str(seen[0].url) == f"https://api.telegram.org/bot{TOKEN}/getMe"


async def test_get_updates_reads_private_text_and_moves_past_everything_else() -> None:
    sent: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        sent.append(json.loads(request.content))
        return ok(
            [
                {
                    "update_id": 10,
                    "message": {
                        "chat": {"id": 5, "type": "private"},
                        "from": {"id": 5, "username": "alice_tg"},
                        "text": "/start code",
                    },
                },
                {"update_id": 11, "edited_message": {"text": "x"}},
                {"update_id": 12, "message": {"chat": {"id": -9, "type": "group"}, "text": "hi"}},
                {"update_id": 13, "message": {"chat": {"id": 6, "type": "private"}, "photo": []}},
            ]
        )

    api = api_with(handler)
    updates = await api.get_updates(offset=9, timeout_s=25)
    await api.aclose()
    assert sent == [{"timeout": 25, "allowed_updates": ["message"], "offset": 9}]
    assert updates == [
        BotUpdate(10, 5, "private", "alice_tg", "/start code"),
        BotUpdate(11),
        BotUpdate(12, -9, "group", None, "hi"),
        BotUpdate(13, 6, "private", None, None),
    ]


async def test_send_message_does_not_expand_links_into_previews() -> None:
    sent: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        sent.append(json.loads(request.content))
        return ok({"message_id": 1})

    api = api_with(handler)
    await api.send_message(77, "hello")
    await api.aclose()
    assert sent == [{"chat_id": 77, "text": "hello", "disable_web_page_preview": True}]


@pytest.mark.parametrize(
    ("response", "kind"),
    [
        (failure(401, "Unauthorized"), "unauthorized"),
        (failure(403, "Forbidden: bot was blocked by the user"), "blocked"),
        (failure(409, "Conflict: terminated by other getUpdates request"), "conflict"),
        (failure(429, "Too Many Requests: retry after 9", retry_after=9), "rate_limited"),
        (failure(500, "Internal Server Error"), "other"),
        (httpx.Response(502, text="<html>bad gateway</html>"), "other"),
    ],
)
async def test_every_failure_has_a_kind_and_never_holds_the_token(
    response: httpx.Response, kind: str
) -> None:
    api = api_with(lambda request: response)
    error = await raised(api.get_me())
    await api.aclose()
    assert error.kind == kind
    assert TOKEN not in str(error) and "api.telegram.org" not in str(error)
    if kind == "rate_limited":
        assert error.retry_after == 9


async def test_a_network_failure_is_a_kind_of_its_own_and_hides_the_address() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError(f"cannot connect to {request.url}")

    api = api_with(handler)
    error = await raised(api.send_message(1, "x"))
    await api.aclose()
    assert error.kind == "network"
    assert "ConnectError" in str(error)
    assert TOKEN not in str(error) and "telegram.org" not in str(error)
    assert error.__cause__ is None  # `from None`: the original message is not chained
