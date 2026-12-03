"""Inviting people, resetting passwords and managing accounts (Phase 36, decisions D-88, D-89).

The admin makes a link and sends it by hand; the person opens it in their own browser. These tests
play both: the owner's client, and `visitor()` clients that hold no cookie until a link gives them
one.
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import sqlite3
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import httpx
import pytest

from app.domain.enums import UserRole
from tests.api_support import BASE_URL, ApiRig, running_api
from tests.factories import OWNER_ID

API = "/api/v1"
BOB = "bob"
BOB_PASSWORD = "bobs own choice"
NEW_PASSWORD = "n3w"


def visitor(rig: ApiRig, octet: int = 1) -> httpx.AsyncClient:
    """A browser with no cookie, at an address of its own (the throttles count per address)."""
    transport = httpx.ASGITransport(
        app=rig.app, raise_app_exceptions=False, client=(f"198.51.100.{octet}", 5000 + octet)
    )
    return httpx.AsyncClient(transport=transport, base_url=BASE_URL)


@asynccontextmanager
async def using(client: httpx.AsyncClient) -> AsyncIterator[httpx.AsyncClient]:
    """A browser that is already in use (a person's, after they accepted an invitation)."""
    try:
        yield client
    finally:
        await client.aclose()


def secret_of(url: str) -> str:
    assert "#" in url, url
    return url.split("#", 1)[1]


async def invite(rig: ApiRig, note: str | None = None, **body: Any) -> tuple[dict[str, Any], str]:
    response = await rig.client.post(f"{API}/invitations", json={"note": note, **body})
    assert response.status_code == 201, response.text
    made = response.json()
    return made["link"], secret_of(made["url"])


async def accept(
    client: httpx.AsyncClient,
    secret: str,
    username: str = BOB,
    password: str = BOB_PASSWORD,
) -> httpx.Response:
    return await client.post(
        f"{API}/auth/invitation/accept",
        json={"secret": secret, "username": username, "password": password},
    )


@pytest.fixture
async def rig(tmp_path: Path) -> AsyncIterator[ApiRig]:
    async with running_api(tmp_path) as running:
        yield running


async def make_bob(rig: ApiRig, octet: int = 1) -> tuple[httpx.AsyncClient, int]:
    """Invite Bob and let him accept; returns his logged-in browser and his number."""
    _, secret = await invite(rig, "@bob")
    browser = visitor(rig, octet)
    response = await accept(browser, secret)
    assert response.status_code == 201, response.text
    people = (await rig.client.get(f"{API}/users")).json()["people"]
    return browser, next(p["id"] for p in people if p["username"] == BOB)


# --- an invitation ---


async def test_an_invitation_makes_an_account_the_person_is_logged_in_as(rig: ApiRig) -> None:
    link, secret = await invite(rig, "@bob on Telegram")
    assert link["state"] == "pending" and link["note"] == "@bob on Telegram"
    assert link["created_by"] == "owner"

    browser = visitor(rig)
    async with browser:
        preview = await browser.post(f"{API}/auth/invitation/check", json={"secret": secret})
        assert preview.status_code == 200, preview.text
        assert preview.json()["invited_by"] == "owner"
        assert "note" not in preview.json()  # the admin's own reminder is not for the invitee

        accepted = await accept(browser, secret)
        assert accepted.status_code == 201, accepted.text
        assert accepted.json() == {"username": BOB, "role": "user", "telegram_username": None}
        assert "qte_session" in accepted.headers["set-cookie"]

        state = (await browser.get(f"{API}/auth/state")).json()
        assert state["authenticated"] is True and state["user"]["username"] == BOB
        # a new account is an empty one: nothing of the owner's, and no admin pages
        assert (await browser.get(f"{API}/groups")).json()["total"] == 0
        assert (await browser.get(f"{API}/users")).status_code == 403

    links = (await rig.client.get(f"{API}/links")).json()["items"]
    assert [(i["state"], i["used_by"]) for i in links] == [("used", BOB)]


async def test_only_a_hash_of_the_secret_is_kept_and_it_is_never_logged(
    rig: ApiRig, caplog: pytest.LogCaptureFixture, capsys: pytest.CaptureFixture[str]
) -> None:
    caplog.set_level(logging.DEBUG)
    _, secret = await invite(rig)
    async with visitor(rig) as browser:
        await browser.post(f"{API}/auth/invitation/check", json={"secret": secret})
        await accept(browser, secret)
    stored = (
        sqlite3.connect(rig.settings.database_path)
        .execute("SELECT token_hash FROM account_links")
        .fetchall()
    )
    assert stored == [(hashlib.sha256(secret.encode()).hexdigest(),)]
    with sqlite3.connect(rig.settings.database_path) as db:
        everything = " ".join(
            str(v) for row in db.execute("SELECT * FROM account_links") for v in row
        )
    assert secret not in everything
    seen = caplog.text + capsys.readouterr().out + capsys.readouterr().err
    assert secret not in seen
    listed = (await rig.client.get(f"{API}/links")).text
    assert secret not in listed  # the list never has it: it is shown once, when made


async def test_a_link_works_once(rig: ApiRig) -> None:
    _, secret = await invite(rig)
    async with visitor(rig, 1) as first, visitor(rig, 2) as second:
        assert (await accept(first, secret)).status_code == 201
        again = await accept(second, secret, username="carol")
        assert again.status_code == 404 and again.json()["error"]["code"] == "link_invalid"
        check = await second.post(f"{API}/auth/invitation/check", json={"secret": secret})
        assert check.status_code == 404


async def test_every_way_a_link_can_be_unusable_gets_the_same_answer(rig: ApiRig) -> None:
    pending, pending_secret = await invite(rig)
    _, used_secret = await invite(rig)
    async with visitor(rig, 9) as someone:
        assert (await accept(someone, used_secret, username="user9")).status_code == 201
    cancelled, cancelled_secret = await invite(rig)
    assert (await rig.client.post(f"{API}/links/{cancelled['id']}/cancel")).status_code == 200
    expired, expired_secret = await invite(rig)
    with sqlite3.connect(rig.settings.database_path) as db:
        db.execute(
            "UPDATE account_links SET expires_at = '2000-01-01 00:00:00.000000' WHERE id = ?",
            (expired["id"],),
        )
    answers = set()
    for number, secret in enumerate(
        (used_secret, cancelled_secret, expired_secret, "a-made-up-secret", "x"), start=20
    ):
        async with visitor(rig, number) as stranger:
            check = await stranger.post(f"{API}/auth/invitation/check", json={"secret": secret})
            take = await accept(stranger, secret, username=f"u{number}")
            answers.add((check.status_code, check.text, take.status_code, take.text))
    assert len(answers) == 1, answers  # the same words whatever went wrong
    assert next(iter(answers))[0] == 404
    # while a good one still works
    async with visitor(rig, 30) as person:
        assert (await accept(person, pending_secret, username="carol")).status_code == 201
    _ = pending


async def test_an_invitation_is_not_a_reset_link(rig: ApiRig) -> None:
    _, secret = await invite(rig)
    async with visitor(rig) as stranger:
        wrong_kind = await stranger.post(f"{API}/auth/reset/check", json={"secret": secret})
        assert wrong_kind.status_code == 404
        used = await stranger.post(
            f"{API}/auth/reset/use", json={"secret": secret, "password": "whatever"}
        )
        assert used.status_code == 404
    async with visitor(rig, 2) as person:  # and it was not used up by the attempts
        assert (await accept(person, secret)).status_code == 201


async def test_of_two_people_opening_one_invitation_at_once_only_one_gets_it(rig: ApiRig) -> None:
    _, secret = await invite(rig)
    async with visitor(rig, 1) as one, visitor(rig, 2) as two:
        answers = await asyncio.gather(
            accept(one, secret, username="first"), accept(two, secret, username="second")
        )
    assert sorted(a.status_code for a in answers) == [201, 404]
    people = (await rig.client.get(f"{API}/users")).json()["people"]
    assert len(people) == 2  # the owner and one more


async def test_a_taken_username_is_refused_and_the_link_is_kept(rig: ApiRig) -> None:
    _, secret = await invite(rig)
    async with visitor(rig) as person:
        taken = await accept(person, secret, username="OWNER")  # the owner's name, other capitals
        assert taken.status_code == 409 and taken.json()["error"]["code"] == "username_taken"
        assert "set-cookie" not in taken.headers
        invalid = await accept(person, secret, username="a")
        assert invalid.status_code == 422 and invalid.json()["error"]["code"] == "invalid_account"
        assert (await accept(person, secret, username="carol")).status_code == 201  # still usable


async def test_the_person_chooses_their_own_password_however_short(rig: ApiRig) -> None:
    _, secret = await invite(rig)
    async with visitor(rig, 1) as person:
        assert (await accept(person, secret, password="a")).status_code == 201
    async with visitor(rig, 2) as later:
        login = await later.post(f"{API}/auth/login", json={"username": BOB, "password": "a"})
        assert login.status_code == 200
    async with visitor(rig, 3) as empty:
        _, other = await invite(rig)
        spaces = await accept(empty, other, username="dan", password="    ")
        assert spaces.status_code == 422 and "only spaces" in spaces.json()["error"]["message"]


async def test_a_link_can_be_cancelled_until_it_is_used(rig: ApiRig) -> None:
    link, secret = await invite(rig)
    cancelled = await rig.client.post(f"{API}/links/{link['id']}/cancel")
    assert cancelled.status_code == 200 and cancelled.json()["state"] == "cancelled"
    async with visitor(rig) as person:
        assert (await accept(person, secret)).status_code == 404
    again = await rig.client.post(f"{API}/links/{link['id']}/cancel")
    assert again.status_code == 409 and again.json()["error"]["code"] == "link_not_pending"


async def test_how_long_a_link_works_is_the_admins_choice_within_limits(rig: ApiRig) -> None:
    default, _ = await invite(rig)
    short, _ = await invite(rig, hours=1)
    month, _ = await invite(rig, hours=720)
    from datetime import datetime

    def hours(link: dict[str, Any]) -> float:
        made = datetime.fromisoformat(link["created_at"])
        return (datetime.fromisoformat(link["expires_at"]) - made).total_seconds() / 3600

    assert round(hours(default)) == 72 and round(hours(short)) == 1 and round(hours(month)) == 720
    for bad in (0, 721, -5):
        response = await rig.client.post(f"{API}/invitations", json={"hours": bad})
        assert response.status_code == 422, bad


async def test_guessing_secrets_is_throttled_per_visitor(rig: ApiRig) -> None:
    async with visitor(rig, 5) as guesser:
        for number in range(5):
            r = await guesser.post(
                f"{API}/auth/invitation/check", json={"secret": f"guess-{number}"}
            )
            assert r.status_code == 404
        locked = await guesser.post(f"{API}/auth/invitation/check", json={"secret": "guess-6"})
        assert locked.status_code == 429 and locked.json()["error"]["code"] == "too_many_attempts"
    _, secret = await invite(rig)
    async with visitor(rig, 6) as somebody_else:  # another address is not locked
        assert (await accept(somebody_else, secret)).status_code == 201


async def test_a_new_links_address_uses_the_public_name_when_there_is_one(tmp_path: Path) -> None:
    async with running_api(
        tmp_path, public_hosts="qte.example.org", trusted_proxy="10.213.33.10"
    ) as rig:
        made = (await rig.client.post(f"{API}/invitations", json={})).json()
        assert made["url"].startswith("https://qte.example.org/invite#")
        none = running_api  # the plain address is used when no public name is set (next test)
        _ = none


async def test_without_a_public_name_the_address_is_the_one_the_admin_is_using(
    rig: ApiRig,
) -> None:
    made = (await rig.client.post(f"{API}/invitations", json={})).json()
    assert made["url"].startswith("http://127.0.0.1/invite#")


# --- resetting a password ---


async def test_a_reset_link_sets_a_new_password_and_ends_the_other_sessions(rig: ApiRig) -> None:
    bob, bob_id = await make_bob(rig)
    other_browser = visitor(rig, 7)
    async with other_browser:
        assert (
            await other_browser.post(
                f"{API}/auth/login", json={"username": BOB, "password": BOB_PASSWORD}
            )
        ).status_code == 200
        made = await rig.client.post(f"{API}/users/{bob_id}/reset-link", json={})
        assert made.status_code == 201, made.text
        assert made.json()["url"].startswith("http://127.0.0.1/reset#")
        assert made.json()["link"]["kind"] == "reset" and made.json()["link"]["user"] == BOB
        secret = secret_of(made.json()["url"])

        async with visitor(rig, 8) as phone:
            preview = await phone.post(f"{API}/auth/reset/check", json={"secret": secret})
            assert preview.status_code == 200 and preview.json()["username"] == BOB
            used = await phone.post(
                f"{API}/auth/reset/use", json={"secret": secret, "password": NEW_PASSWORD}
            )
            assert used.status_code == 200, used.text
            assert (await phone.get(f"{API}/auth/state")).json()["authenticated"] is True
            again = await phone.post(
                f"{API}/auth/reset/use", json={"secret": secret, "password": "another"}
            )
            assert again.status_code == 404  # once

        # every other browser of Bob's was logged out, the old password is gone, the new one works
        assert (await bob.get(f"{API}/auth/state")).json()["authenticated"] is False
        assert (await other_browser.get(f"{API}/auth/state")).json()["authenticated"] is False
        old = await other_browser.post(
            f"{API}/auth/login", json={"username": BOB, "password": BOB_PASSWORD}
        )
        assert old.status_code == 401
        new = await other_browser.post(
            f"{API}/auth/login", json={"username": BOB, "password": NEW_PASSWORD}
        )
        assert new.status_code == 200
    await bob.aclose()


async def test_the_admins_password_is_not_reset_by_a_link(rig: ApiRig) -> None:
    refused = await rig.client.post(f"{API}/users/{OWNER_ID}/reset-link", json={})
    assert refused.status_code == 409 and refused.json()["error"]["code"] == "cannot_change_admin"
    missing = await rig.client.post(f"{API}/users/999/reset-link", json={})
    assert missing.status_code == 404


# --- "Forgot password?" ---


async def test_forgot_password_tells_the_admin_and_says_the_same_to_everybody(rig: ApiRig) -> None:
    bob, bob_id = await make_bob(rig)
    await bob.aclose()
    async with visitor(rig, 11) as page:
        known = await page.post(f"{API}/auth/forgot", json={"username": BOB})
        unknown = await page.post(f"{API}/auth/forgot", json={"username": "nobody-at-all"})
        admin = await page.post(f"{API}/auth/forgot", json={"username": "owner"})
        again = await page.post(f"{API}/auth/forgot", json={"username": BOB})
    assert known.status_code == unknown.status_code == admin.status_code == 200
    assert known.json() == unknown.json() == admin.json() == again.json()
    seen = (await rig.client.get(f"{API}/users")).json()
    assert [r["username"] for r in seen["requests"]] == [BOB]  # one, and only for a real person
    assert seen["requests"][0]["user_id"] == bob_id
    assert next(p for p in seen["people"] if p["id"] == bob_id)["reset_requested"] is True

    # the admin answers with a reset link, which settles the request
    assert (await rig.client.post(f"{API}/users/{bob_id}/reset-link", json={})).status_code == 201
    after = (await rig.client.get(f"{API}/users")).json()
    assert after["requests"] == []


async def test_a_request_can_be_dismissed(rig: ApiRig) -> None:
    bob, _ = await make_bob(rig)
    await bob.aclose()
    async with visitor(rig, 12) as page:
        await page.post(f"{API}/auth/forgot", json={"username": BOB})
    request_id = (await rig.client.get(f"{API}/users")).json()["requests"][0]["id"]
    assert (await rig.client.post(f"{API}/users/requests/{request_id}/dismiss")).status_code == 204
    assert (await rig.client.get(f"{API}/users")).json()["requests"] == []
    assert (await rig.client.post(f"{API}/users/requests/{request_id}/dismiss")).status_code == 404


async def test_forgot_password_is_throttled_per_visitor(rig: ApiRig) -> None:
    async with visitor(rig, 13) as page:
        for number in range(5):
            r = await page.post(f"{API}/auth/forgot", json={"username": f"somebody{number}"})
            assert r.status_code == 200
        locked = await page.post(f"{API}/auth/forgot", json={"username": "somebody5"})
        assert locked.status_code == 429


# --- managing people ---


async def test_the_admin_sees_each_persons_status_and_nothing_of_their_trading(
    rig: ApiRig,
) -> None:
    bob, bob_id = await make_bob(rig)
    async with using(bob):
        assert (await bob.post(f"{API}/engine/start")).status_code == 200
    people = (await rig.client.get(f"{API}/users")).json()["people"]
    row = next(p for p in people if p["id"] == bob_id)
    assert set(row) == {
        "id",
        "username",
        "role",
        "active",
        "created_at",
        "last_seen_at",
        "telegram_username",
        "telegram_connected",
        "telegram_blocked",
        "engine_running",
        "account_type",
        "brokers_connected",
        "reset_requested",
    }  # a status: no trades, balances, groups or logins
    assert row["engine_running"] is True and row["account_type"] == "demo"
    assert row["active"] is True and row["role"] == "user" and row["last_seen_at"] is not None
    owner = next(p for p in people if p["id"] == OWNER_ID)
    assert owner["role"] == "admin" and owner["engine_running"] is False


async def test_deactivating_a_person_signs_them_out_closes_their_feed_and_stops_their_engine(
    rig: ApiRig,
) -> None:
    bob, bob_id = await make_bob(rig)
    async with using(bob):
        assert (await bob.post(f"{API}/engine/start")).status_code == 200
        workspace = rig.app.state.workspaces.peek(bob_id)
        feed = workspace.hub.register()  # a dashboard of Bob's, connected
        assert workspace.trading is not None and not feed.closed

        done = await rig.client.post(f"{API}/users/{bob_id}/deactivate")
        assert done.status_code == 200 and done.json()["active"] is False
        assert done.json()["engine_running"] is False

        assert feed.closed  # the live feed was closed at once
        assert workspace.trading is None and workspace.controller.desired is False
        assert (await bob.get(f"{API}/auth/state")).json()["authenticated"] is False
        assert (await bob.get(f"{API}/groups")).status_code == 401
    async with visitor(rig, 40) as later:
        right = await later.post(
            f"{API}/auth/login", json={"username": BOB, "password": BOB_PASSWORD}
        )
        assert right.status_code == 403 and right.json()["error"]["code"] == "account_deactivated"
        wrong = await later.post(f"{API}/auth/login", json={"username": BOB, "password": "nope"})
        assert wrong.status_code == 401  # says nothing about the account to somebody who guesses

        # reactivating lets them in again; their engine stays off until they start it
        back = await rig.client.post(f"{API}/users/{bob_id}/reactivate")
        assert back.status_code == 200 and back.json()["active"] is True
        login = await later.post(
            f"{API}/auth/login", json={"username": BOB, "password": BOB_PASSWORD}
        )
        assert login.status_code == 200
        assert (await later.get(f"{API}/engine")).json()["state"] == "stopped"


async def test_the_admin_cannot_be_deactivated(rig: ApiRig) -> None:
    refused = await rig.client.post(f"{API}/users/{OWNER_ID}/deactivate")
    assert refused.status_code == 409 and refused.json()["error"]["code"] == "cannot_change_admin"
    assert (await rig.client.get(f"{API}/groups")).status_code == 200  # still logged in
    assert (await rig.client.post(f"{API}/users/999/deactivate")).status_code == 404


async def test_signing_a_person_out_everywhere_keeps_the_account(rig: ApiRig) -> None:
    bob, bob_id = await make_bob(rig)
    second = visitor(rig, 41)
    async with using(bob), second:
        await second.post(f"{API}/auth/login", json={"username": BOB, "password": BOB_PASSWORD})
        await bob.get(f"{API}/groups")
        feed = rig.app.state.workspaces.peek(bob_id).hub.register()
        done = await rig.client.post(f"{API}/users/{bob_id}/sign-out")
        assert done.status_code == 200 and done.json()["active"] is True
        assert feed.closed
        for browser in (bob, second):
            assert (await browser.get(f"{API}/auth/state")).json()["authenticated"] is False
        login = await second.post(
            f"{API}/auth/login", json={"username": BOB, "password": BOB_PASSWORD}
        )
        assert login.status_code == 200  # they can simply log in again


async def test_a_person_who_is_not_the_admin_reaches_none_of_the_people_pages(
    rig: ApiRig,
) -> None:
    bob, bob_id = await make_bob(rig)
    async with using(bob):
        for method, path in (
            ("GET", "/users"),
            ("POST", "/invitations"),
            ("GET", "/links"),
            ("POST", f"/users/{OWNER_ID}/deactivate"),
            ("POST", f"/users/{bob_id}/reset-link"),
            ("POST", f"/users/{bob_id}/reset-link/send"),
            ("GET", "/bot"),
            ("PUT", "/bot/token"),
            ("DELETE", "/bot/token"),
            ("POST", "/links/1/cancel"),
            ("POST", "/users/requests/1/dismiss"),
        ):
            response = await bob.request(method, f"{API}{path}", json={})
            assert response.status_code == 403, (method, path, response.text)
            assert response.json()["error"]["code"] == "admin_only"


async def test_the_person_sets_their_own_telegram_name_and_the_admin_sees_it(
    rig: ApiRig,
) -> None:
    bob, bob_id = await make_bob(rig)
    async with using(bob):
        saved = await bob.put(f"{API}/auth/profile", json={"telegram_username": "@bob_trader"})
        assert saved.status_code == 200 and saved.json()["telegram_username"] == "bob_trader"
        state = (await bob.get(f"{API}/auth/state")).json()
        assert state["user"]["telegram_username"] == "bob_trader"
        bad = await bob.put(f"{API}/auth/profile", json={"telegram_username": "ab"})
        assert bad.status_code == 422 and bad.json()["error"]["code"] == "invalid_account"
    people = (await rig.client.get(f"{API}/users")).json()["people"]
    assert next(p for p in people if p["id"] == bob_id)["telegram_username"] == "bob_trader"
    async with visitor(rig, 42) as another:
        assert (await another.put(f"{API}/auth/profile", json={})).status_code == 401
    cleared = await rig.client.put(f"{API}/auth/profile", json={"telegram_username": ""})
    assert cleared.json()["telegram_username"] is None


async def test_a_deactivated_persons_engine_does_not_come_back_with_the_application(
    tmp_path: Path,
) -> None:
    async with running_api(tmp_path) as rig:
        bob, bob_id = await make_bob(rig)
        async with using(bob):
            assert (await bob.post(f"{API}/engine/start")).status_code == 200
        db_path = rig.settings.database_path
    # what a deactivated person with an engine left on would look like at the next start
    with sqlite3.connect(db_path) as db:
        db.execute("UPDATE users SET active = 0 WHERE username = ?", (BOB,))
        db.execute(
            "INSERT OR REPLACE INTO user_settings (user_id, key, value, updated_at) "
            "VALUES (?, 'engine.desired', 'true', '2026-12-03 00:00:00.000000')",
            (bob_id,),
        )
    async with running_api(tmp_path) as again:
        assert again.app.state.workspaces.peek(bob_id) is None  # not even built
        assert [p.user_id for p in again.parts] == []  # and no engine for them


async def test_a_login_records_when_the_person_was_last_seen(rig: ApiRig) -> None:
    bob, bob_id = await make_bob(rig)
    await bob.aclose()
    with sqlite3.connect(rig.settings.database_path) as db:
        db.execute("UPDATE users SET last_seen_at = NULL WHERE id = ?", (bob_id,))
    async with visitor(rig, 50) as again:
        await again.post(f"{API}/auth/login", json={"username": BOB, "password": BOB_PASSWORD})
    people = (await rig.client.get(f"{API}/users")).json()["people"]
    assert next(p for p in people if p["id"] == bob_id)["last_seen_at"] is not None


async def test_the_role_of_an_invited_person_is_user(rig: ApiRig) -> None:
    _, bob_id = await make_bob(rig)
    people = (await rig.client.get(f"{API}/users")).json()["people"]
    assert next(p for p in people if p["id"] == bob_id)["role"] == UserRole.USER.value
