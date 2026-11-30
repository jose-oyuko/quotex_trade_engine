"""A public address through a proxy (Phase 33, decision D-86): which names are served, what is
believed from the proxy, and what that changes for the login cookie, the login throttle and
FastAPI's own pages. The proxy itself (Caddy) is not needed: requests are made to look as if they
came from its address."""

from __future__ import annotations

from collections.abc import MutableMapping
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from app.api.security import SecurityMiddleware
from app.core.config import Settings
from tests.api_support import OWNER_NAME, OWNER_PASSWORD, running_api

API = "/api/v1"
PUBLIC = "1-2-3-4.sslip.io"
PROXY = "10.213.33.10"
BEHIND = {"public_hosts": PUBLIC, "trusted_proxy": PROXY}


def via_proxy(visitor: str, *, proto: str = "https") -> dict[str, str]:
    """What Caddy adds to a visitor's request."""
    return {"Host": PUBLIC, "X-Forwarded-For": visitor, "X-Forwarded-Proto": proto}


async def log_in(rig: Any, headers: dict[str, str], *, username: str = OWNER_NAME) -> Any:
    password = OWNER_PASSWORD if username == OWNER_NAME else "wrong password"
    return await rig.client.post(
        f"{API}/auth/login", json={"username": username, "password": password}, headers=headers
    )


# --- the settings ----------------------------------------------------------------------------


def test_public_names_are_bare_host_names_and_need_the_proxy() -> None:
    settings = Settings(_env_file=None, public_hosts=" B.example ,a.example", trusted_proxy=PROXY)  # type: ignore[call-arg]
    assert settings.public_host_names == {"a.example", "b.example"}
    for bad in ("https://a.example", "a.example:443", "*.example", "a.example/x", ".a.example"):
        with pytest.raises(ValidationError, match="bare host name"):
            Settings(_env_file=None, public_hosts=bad, trusted_proxy=PROXY)  # type: ignore[call-arg]
    with pytest.raises(ValidationError, match="needs TRUSTED_PROXY"):
        Settings(_env_file=None, public_hosts=PUBLIC)  # type: ignore[call-arg]


def test_the_trusted_proxy_is_one_address_or_network_never_everyone() -> None:
    assert Settings(_env_file=None, trusted_proxy=" 10.213.33.10 ").trusted_proxy == PROXY  # type: ignore[call-arg]
    network = Settings(_env_file=None, trusted_proxy="10.213.33.7/24").trusted_proxy  # type: ignore[call-arg]
    assert network == "10.213.33.0/24"
    for bad in ("caddy", "0.0.0.0/0", "::/0", "*"):
        with pytest.raises(ValidationError, match="TRUSTED_PROXY"):
            Settings(_env_file=None, trusted_proxy=bad)  # type: ignore[call-arg]


def test_by_default_nothing_changes() -> None:
    settings = Settings(_env_file=None)  # type: ignore[call-arg]
    assert settings.public_hosts == "" and settings.trusted_proxy == ""
    assert settings.public_host_names == frozenset()


# --- names ----------------------------------------------------------------------------------------


async def test_the_public_name_is_served_and_every_other_name_still_refused(
    tmp_path: Path,
) -> None:
    async with running_api(
        tmp_path, logged_in=False, client_address=(PROXY, 5000), **BEHIND
    ) as rig:
        for host in (PUBLIC, PUBLIC.upper(), f"{PUBLIC}:443", "localhost", "127.0.0.1:8000"):
            ok = await rig.client.get(f"{API}/health", headers={"Host": host})
            assert ok.status_code == 200, host
        for host in ("evil.example", f"x.{PUBLIC}", f"{PUBLIC}.evil.example"):
            refused = await rig.client.get(f"{API}/health", headers={"Host": host})
            assert refused.status_code == 403, host
            assert refused.json()["error"]["code"] == "host_not_allowed"


async def test_without_the_setting_the_public_name_is_refused(tmp_path: Path) -> None:
    async with running_api(tmp_path, logged_in=False) as rig:
        refused = await rig.client.get(f"{API}/health", headers={"Host": PUBLIC})
        assert refused.status_code == 403


async def test_the_api_pages_answer_only_on_localhost(tmp_path: Path) -> None:
    async with running_api(
        tmp_path, logged_in=False, client_address=(PROXY, 5000), **BEHIND
    ) as rig:
        for path in ("/docs", "/redoc", "/openapi.json"):
            local = await rig.client.get(path, headers={"Host": "127.0.0.1:8000"})
            assert local.status_code == 200, path
            public = await rig.client.get(path, headers=via_proxy("203.0.113.5"))
            assert public.status_code == 404, path
            assert public.json()["error"]["code"] == "not_found"
        # the dashboard's own API is not affected
        assert (await rig.client.get(f"{API}/health", headers=via_proxy("203.0.113.5"))).is_success


# --- what is believed from the proxy -------------------------------------------------------------


async def test_behind_the_proxy_over_https_the_login_cookie_is_https_only(tmp_path: Path) -> None:
    async with running_api(
        tmp_path, logged_in=False, client_address=(PROXY, 5000), **BEHIND
    ) as rig:
        await rig.app.state.auth.set_owner(username=OWNER_NAME, password=OWNER_PASSWORD)
        response = await log_in(rig, via_proxy("203.0.113.5"))
        assert response.status_code == 200
        cookie = response.headers["set-cookie"].lower()
        assert "secure" in cookie and "httponly" in cookie and "samesite=strict" in cookie


async def test_forwarded_headers_from_anyone_else_change_nothing(tmp_path: Path) -> None:
    """Through the SSH tunnel (or any other address) a forged header is ignored: plain http stays
    plain, so the cookie is not marked HTTPS-only (it would then never be sent back)."""
    async with running_api(tmp_path, logged_in=False, **BEHIND) as rig:
        await rig.app.state.auth.set_owner(username=OWNER_NAME, password=OWNER_PASSWORD)
        response = await log_in(rig, via_proxy("203.0.113.5"))
        assert response.status_code == 200
        assert "secure" not in response.headers["set-cookie"].lower()


async def test_on_plain_local_http_the_cookie_is_not_https_only(tmp_path: Path) -> None:
    async with running_api(tmp_path, logged_in=False) as rig:
        await rig.app.state.auth.set_owner(username=OWNER_NAME, password=OWNER_PASSWORD)
        response = await log_in(rig, {})
        assert response.status_code == 200
        assert "secure" not in response.headers["set-cookie"].lower()


async def test_failed_logins_are_counted_per_visitor_behind_the_proxy(tmp_path: Path) -> None:
    """One visitor guessing does not lock everyone out: the proxy's address is not the key."""
    async with running_api(
        tmp_path, logged_in=False, client_address=(PROXY, 5000), **BEHIND
    ) as rig:
        await rig.app.state.auth.set_owner(username=OWNER_NAME, password=OWNER_PASSWORD)
        guesser = via_proxy("203.0.113.66")
        for attempt in range(5):  # a new name each time, so only the address adds up
            response = await log_in(rig, guesser, username=f"guess{attempt}")
            assert response.status_code == 401
        assert (await log_in(rig, guesser)).status_code == 429  # that visitor is locked
        assert (await log_in(rig, via_proxy("198.51.100.7"))).status_code == 200  # another is not


async def test_forged_addresses_from_elsewhere_do_not_escape_the_throttle(tmp_path: Path) -> None:
    async with running_api(tmp_path, logged_in=False, **BEHIND) as rig:
        await rig.app.state.auth.set_owner(username=OWNER_NAME, password=OWNER_PASSWORD)
        for attempt in range(5):
            forged = via_proxy(f"203.0.113.{attempt}")
            assert (await log_in(rig, forged, username=f"guess{attempt}")).status_code == 401
        # every attempt counted against the real address, whatever the header claimed
        assert (await log_in(rig, via_proxy("198.51.100.7"))).status_code == 429


# --- the WebSocket and other sites ----------------------------------------------------------------


async def _websocket(middleware: SecurityMiddleware, headers: dict[str, str]) -> str:
    """Run one WebSocket handshake through the middleware: `passed` or the refusal's status."""
    sent: list[MutableMapping[str, Any]] = []
    passed = False

    async def app(scope: Any, receive: Any, send: Any) -> None:
        nonlocal passed
        passed = True

    async def receive() -> MutableMapping[str, Any]:
        return {"type": "websocket.connect"}

    async def send(message: MutableMapping[str, Any]) -> None:
        sent.append(message)

    scope = {
        "type": "websocket",
        "path": "/ws",
        "headers": [(k.lower().encode(), v.encode()) for k, v in headers.items()],
    }
    middleware.app = app
    await middleware(scope, receive, send)
    return "passed" if passed else str(sent[0].get("status", sent[0]["type"]))


async def test_live_updates_open_from_the_public_page_and_not_from_another_site() -> None:
    async def nothing(scope: Any, receive: Any, send: Any) -> None:
        return

    middleware = SecurityMiddleware(nothing, check_host=True, public_hosts=frozenset({PUBLIC}))
    own = await _websocket(middleware, {"Host": PUBLIC, "Origin": f"https://{PUBLIC}"})
    assert own == "passed"
    other = await _websocket(middleware, {"Host": PUBLIC, "Origin": "https://evil.example"})
    assert other != "passed"


async def test_commands_from_another_site_are_refused_on_the_public_name(tmp_path: Path) -> None:
    async with running_api(tmp_path, client_address=(PROXY, 5000), **BEHIND) as rig:
        hostile = {**via_proxy("203.0.113.5"), "Origin": "https://evil.example"}
        refused = await rig.client.post(f"{API}/kill-switch", headers=hostile)
        assert refused.status_code == 403
        assert refused.json()["error"]["code"] == "origin_not_allowed"
