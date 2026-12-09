"""Two people on one installation (decision D-87, Phase 34): nobody sees, changes or hears anything
that belongs to somebody else.

The owner has data of every kind. A second person, made straight in the database (there are no
invitations yet), logs in through the real API and asks for it in every way there is. Each test that
says "nothing" first shows the owner *does* get something, so an empty answer means "not yours" and
not "there was nothing".
"""

from __future__ import annotations

import asyncio
import sqlite3
from collections.abc import AsyncIterator
from datetime import timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.auth.passwords import hash_password_async
from app.backtest.store import BacktestStore
from app.db.models import StoredSecret, User
from app.db.repositories import (
    ChainRepository,
    GroupRepository,
    RiskEventRepository,
    SessionRepository,
    SignalRepository,
    TradeRepository,
)
from app.domain.enums import (
    AccountType,
    ChainStatus,
    GroupSource,
    RunState,
    TradeStatus,
    UserRole,
)
from app.domain.ids import new_id
from app.events.types import SignalReceived
from app.vault.crypto import generate_key
from app.vault.errors import SecretUnreadableError
from tests.api_support import BASE_URL, GROUP_BODY, ApiRig, group_body, running_api
from tests.factories import (
    NOW,
    OWNER_ID,
    make_chain,
    make_group,
    make_risk_event,
    make_session,
    make_session_run,
    make_settings,
    make_signal,
    make_simulation,
    make_simulation_trade,
    make_trade,
)

API = "/api/v1"
OTHER_NAME = "other"
OTHER_PASSWORD = "another good password"
KEY = generate_key()

CHAIN_ID = new_id()
SIGNAL_ID = new_id()
TRADE_ID = new_id()
SIMULATION_ID = new_id()

Factory = async_sessionmaker[AsyncSession]


async def seed(factory: Factory) -> None:
    """One of everything, the owner's."""
    async with factory.begin() as db:
        groups = GroupRepository(db, OWNER_ID)
        group = await groups.add(make_group())
        assert group.id == 1
        await groups.save_settings(make_settings(group.id))
        await SignalRepository(db, OWNER_ID).upsert(make_signal(group.id, id=SIGNAL_ID))
        await ChainRepository(db, OWNER_ID).upsert(
            make_chain(group.id, SIGNAL_ID, id=CHAIN_ID, status=ChainStatus.COMPLETED)
        )
        await TradeRepository(db, OWNER_ID).upsert(
            make_trade(
                CHAIN_ID,
                group.id,
                id=TRADE_ID,
                status=TradeStatus.WON,
                profit=Decimal("0.80"),
                settled_at=NOW + timedelta(hours=1),
            )
        )
        await RiskEventRepository(db, OWNER_ID).add(make_risk_event())
        hidden = await groups.add(
            make_group(telegram_chat_id=None, title="session group", source=GroupSource.SESSION)
        )
        assert hidden.id is not None
        await groups.save_settings(make_settings(hidden.id))
        repo = SessionRepository(db, OWNER_ID)
        stored = await repo.add(make_session(group_id=hidden.id))
        assert stored.id is not None
        run = make_session_run(stored.id, state=RunState.ENDED)
        await repo.upsert_run(run)
        await repo.upsert_simulation(make_simulation(run.id, stored.id, id=SIMULATION_ID))
        await repo.add_simulation_trade(make_simulation_trade(SIMULATION_ID))


@pytest.fixture
async def rig(tmp_path: Path) -> AsyncIterator[ApiRig]:
    async with running_api(tmp_path, seed=seed, secret_key=KEY) as running:
        yield running


@pytest.fixture
async def other(rig: ApiRig) -> AsyncIterator[httpx.AsyncClient]:
    """A second person, logged in."""
    async with rig.app.state.session_factory.begin() as db:
        db.add(
            User(
                username=OTHER_NAME,
                password_hash=await hash_password_async(OTHER_PASSWORD),
                role=UserRole.USER,
                created_at=NOW,
                updated_at=NOW,
                password_changed_at=NOW,
            )
        )
    transport = httpx.ASGITransport(
        app=rig.app, raise_app_exceptions=False, client=("127.0.0.1", 9)
    )
    async with httpx.AsyncClient(transport=transport, base_url=BASE_URL) as client:
        response = await client.post(
            f"{API}/auth/login", json={"username": OTHER_NAME, "password": OTHER_PASSWORD}
        )
        assert response.status_code == 200, response.text
        yield client


def total_of(body: Any) -> int:
    """How many things a list answer holds, whatever its shape."""
    if isinstance(body, dict) and "total" in body:
        return int(body["total"])
    if isinstance(body, dict) and "items" in body:
        return len(body["items"])
    assert isinstance(body, list)
    return len(body)


# --- the owner has things (so an empty answer for somebody else means something) ---


async def test_the_owner_has_data_of_every_kind(rig: ApiRig) -> None:
    for path in ("groups", "chains", "trades", "history", "signals", "sessions", "risk/events"):
        response = await rig.client.get(f"{API}/{path}")
        assert response.status_code == 200, path
        assert total_of(response.json()) > 0, path
    summary = (
        await rig.client.get(f"{API}/reports/summary", params={"account_type": "demo"})
    ).json()
    assert summary["metrics"]["trades"] > 0


# --- lists ---


async def test_every_list_is_empty_for_somebody_else(rig: ApiRig, other: httpx.AsyncClient) -> None:
    for path in (
        "groups",
        "chains",
        "trades",
        "history",
        "signals",
        "sessions",
        "sessions/runs",
        "risk/events",
    ):
        response = await other.get(f"{API}/{path}")
        assert response.status_code == 200, path
        assert total_of(response.json()) == 0, path


async def test_reports_never_span_people(rig: ApiRig, other: httpx.AsyncClient) -> None:
    demo = {"account_type": "demo"}

    async def report(client: httpx.AsyncClient, name: str, **extra: str) -> dict[str, Any]:
        response = await client.get(f"{API}/reports/{name}", params={**demo, **extra})
        assert response.status_code == 200, name
        body: dict[str, Any] = response.json()
        return body

    assert (await report(rig.client, "summary"))["metrics"]["trades"] > 0
    assert (await report(other, "summary"))["metrics"]["trades"] == 0
    assert (await report(rig.client, "breakdown", by="group"))["rows"] != []
    assert (await report(other, "breakdown", by="group"))["rows"] == []
    assert (await report(rig.client, "equity"))["points"] != []
    assert (await report(other, "equity"))["points"] == []
    assert (await report(rig.client, "depth"))["chains"] > 0
    assert (await report(other, "depth"))["chains"] == 0


async def test_a_download_of_trades_holds_only_the_askers_own(
    rig: ApiRig, other: httpx.AsyncClient
) -> None:
    async def lines(client: httpx.AsyncClient) -> int:
        response = await client.get(
            f"{API}/reports/export/trades.csv", params={"account_type": "demo"}
        )
        assert response.status_code == 200
        return len(response.text.strip().splitlines())

    assert await lines(rig.client) > 1  # the header and the owner's trade
    assert await lines(other) == 1  # the header and nothing else


# --- by id: another person's thing does not exist ---


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/groups/1"),
        ("DELETE", "/groups/1"),
        ("GET", "/groups/1/risk"),
        ("GET", f"/chains/{CHAIN_ID}"),
        ("GET", f"/trades/{TRADE_ID}"),
        ("GET", f"/signals/{SIGNAL_ID}"),
        ("GET", "/sessions/1"),
        ("GET", f"/sessions/simulations/{SIMULATION_ID}/history"),
        ("DELETE", "/sessions/1"),
    ],  # what needs a running engine (pause, start...) says 503 to anybody whose engine is off
)
async def test_the_owners_things_are_not_found_by_somebody_else(
    rig: ApiRig, other: httpx.AsyncClient, method: str, path: str
) -> None:
    theirs = await other.request(method, f"{API}{path}")
    assert theirs.status_code == 404, (method, path, theirs.text)
    if method == "GET":  # and it is really there for the owner
        assert (await rig.client.request(method, f"{API}{path}")).status_code == 200


async def test_a_group_of_somebody_else_cannot_be_changed(
    rig: ApiRig, other: httpx.AsyncClient
) -> None:
    edit = {"title": "stolen", "enabled": True, "settings": GROUP_BODY["settings"]}
    response = await other.put(f"{API}/groups/1", json=edit)
    assert response.status_code == 404, response.text
    mine = (await rig.client.get(f"{API}/groups/1")).json()
    assert mine["title"] != "stolen"


async def test_two_people_may_follow_the_same_chat(rig: ApiRig, other: httpx.AsyncClient) -> None:
    mine = (await rig.client.get(f"{API}/groups/1")).json()
    chat = mine["telegram_chat_id"]
    created = await other.post(f"{API}/groups", json=group_body(telegram_chat_id=chat))
    assert created.status_code == 201, created.text
    assert total_of((await other.get(f"{API}/groups")).json()) == 1
    assert total_of((await rig.client.get(f"{API}/groups")).json()) == 1  # still only their own


async def test_a_backtest_belongs_to_the_person_who_ran_it(
    rig: ApiRig, other: httpx.AsyncClient
) -> None:
    store = BacktestStore(rig.settings.history_path)
    row = store.new_backtest(OWNER_ID, "mine", "{}", NOW)
    for method, path in (
        ("GET", f"/backtests/{row.id}"),
        ("GET", f"/backtests/{row.id}/chains"),
        ("GET", f"/backtests/{row.id}/pairs"),
        ("GET", f"/backtests/{row.id}/replay?start=2023-11-15T10:00:00Z&end=2023-11-15T11:00:00Z"),
        ("POST", f"/backtests/{row.id}/cancel"),
        ("DELETE", f"/backtests/{row.id}"),
    ):
        assert (await other.request(method, f"{API}{path}")).status_code == 404, (method, path)
    assert total_of((await other.get(f"{API}/backtests")).json()) == 0
    assert len(store.backtests(OWNER_ID)) == 1  # the owner has it, and the delete did nothing
    assert store.backtests(2) == []
    assert store.backtest(2, row.id) is None and store.chains(2, row.id) == ([], 0)
    assert store.chains_started_between(2, row.id, 0, 0, 2_000_000_000, 10) == ([], 0)
    assert store.delete_backtest(2, row.id) is False
    assert store.backtest(OWNER_ID, row.id) is not None


async def test_a_backtest_from_before_people_were_told_apart_is_the_admins_once_claimed(
    rig: ApiRig,
) -> None:
    store = BacktestStore(rig.settings.history_path)
    row = store.new_backtest(OWNER_ID, "old", "{}", NOW)
    with sqlite3.connect(rig.settings.history_path) as db:
        db.execute("UPDATE backtests SET user_id = NULL")  # what an older file looks like
    assert store.backtest(OWNER_ID, row.id) is None  # nobody's, so nobody finds it
    assert store.claim_unowned_backtests(OWNER_ID) == 1
    assert store.backtest(OWNER_ID, row.id) is not None
    assert store.backtest(2, row.id) is None


# --- settings are a person's own ---


async def test_stored_logins_are_each_persons_own(rig: ApiRig, other: httpx.AsyncClient) -> None:
    put = await rig.client.put(f"{API}/secrets/deriv_app_id", json={"value": "12345"})
    assert put.status_code == 200, put.text

    def is_set(body: dict[str, Any]) -> bool:
        return next(i for i in body["items"] if i["name"] == "deriv_app_id")["is_set"]

    assert is_set((await rig.client.get(f"{API}/secrets")).json())
    assert not is_set((await other.get(f"{API}/secrets")).json())
    assert await rig.ws.vault.get("deriv_app_id") == "12345"
    workspace = rig.app.state.workspaces.peek(2)  # built by the request above
    assert workspace is not None
    assert await workspace.vault.get("deriv_app_id") is None


async def test_a_login_copied_into_somebody_elses_row_cannot_be_read(
    rig: ApiRig, other: httpx.AsyncClient
) -> None:
    await rig.client.put(f"{API}/secrets/deriv_app_id", json={"value": "12345"})
    await other.get(f"{API}/status")  # their workspace is built
    async with rig.app.state.session_factory.begin() as db:
        sealed = await db.scalar(
            select(StoredSecret.ciphertext).where(StoredSecret.user_id == OWNER_ID)
        )
        assert sealed is not None
        db.add(
            StoredSecret(
                user_id=2, name="deriv_app_id", ciphertext=sealed, created_at=NOW, updated_at=NOW
            )
        )
    workspace = rig.app.state.workspaces.peek(2)
    assert workspace is not None
    with pytest.raises(SecretUnreadableError):
        await workspace.vault.get("deriv_app_id")
    assert await rig.ws.vault.get("deriv_app_id") == "12345"  # the owner's own still reads


async def test_risk_limits_are_each_persons_own(rig: ApiRig, other: httpx.AsyncClient) -> None:
    changed = await rig.client.put(f"{API}/risk/limits", json={"max_stake": "7.00"})
    assert changed.status_code == 200, changed.text

    async def max_stake(client: httpx.AsyncClient) -> str | None:
        body = (await client.get(f"{API}/risk")).json()
        return body["controls"]["limits"]["max_stake"]  # type: ignore[no-any-return]

    assert await max_stake(rig.client) == "7.00"
    assert await max_stake(other) is None


async def test_demo_or_real_and_the_engine_are_each_persons_own(
    rig: ApiRig, other: httpx.AsyncClient
) -> None:
    theirs = (await other.get(f"{API}/engine")).json()
    assert theirs["state"] == "stopped" and theirs["desired"] is False
    assert (await other.get(f"{API}/account")).json()["real_trading_allowed"] is False
    workspace = rig.app.state.workspaces.peek(2)
    assert workspace is not None
    assert workspace.controller is not rig.ws.controller
    assert workspace.live is not rig.ws.live
    assert workspace.hub is not rig.ws.hub


# --- what belongs to the installation is the admin's ---


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/settings"),
        ("PUT", "/settings"),
        ("GET", "/settings/env-logins"),
        ("POST", "/settings/env-logins/import"),
        ("DELETE", "/prices/EURUSD"),
        ("GET", "/bot"),
        ("PUT", "/bot/token"),
        ("DELETE", "/bot/token"),
    ],
)
async def test_the_installations_settings_are_the_admins(
    rig: ApiRig, other: httpx.AsyncClient, method: str, path: str
) -> None:
    body = {"values": {"log_level": "INFO"}} if path == "/settings" and method == "PUT" else None
    if path == "/bot/token" and method == "PUT":
        body = {"token": "not a token"}
    refused = await other.request(method, f"{API}{path}", json=body)
    assert refused.status_code == 403, (method, path, refused.text)
    assert refused.json()["error"]["code"] == "admin_only"
    allowed = await rig.client.request(method, f"{API}{path}", json=body)
    assert allowed.status_code != 403, (method, path)


# --- the live feed ---


async def test_each_person_hears_only_their_own_events(
    rig: ApiRig, other: httpx.AsyncClient
) -> None:
    await other.get(f"{API}/status")  # their workspace is built
    theirs = rig.app.state.workspaces.peek(2).hub
    mine = rig.ws.hub
    mine_client, theirs_client = mine.register(), theirs.register()
    for client, hub in ((mine_client, mine), (theirs_client, theirs)):
        assert '"snapshot"' in await client.next_text(hub.heartbeat_s)
    event = SignalReceived(occurred_at=NOW, signal=make_signal(1, raw_text="only for the owner"))
    rig.app.state.bus.scoped(OWNER_ID).publish(event)
    assert "only for the owner" in await mine_client.next_text(5)
    # the other person's feed has nothing to say but a heartbeat
    assert '"heartbeat"' in await theirs_client.next_text(theirs.heartbeat_s)
    assert theirs.seq == 0


async def test_an_event_with_nobodys_number_reaches_nobodys_feed(
    rig: ApiRig, other: httpx.AsyncClient
) -> None:
    await other.get(f"{API}/status")
    hubs = [rig.ws.hub, rig.app.state.workspaces.peek(2).hub]
    before = [hub.seq for hub in hubs]
    rig.app.state.bus.publish(SignalReceived(occurred_at=NOW, signal=make_signal(1)))
    await asyncio.sleep(0.1)  # long enough for a hub to have taken it, were it going to
    assert [hub.seq for hub in hubs] == before


# --- the writer ---


async def test_the_writer_stores_an_event_under_its_person_and_refuses_one_without(
    rig: ApiRig,
) -> None:
    writer = rig.app.state.writer
    failed_before = writer.stats.failed
    stranger = make_signal(1, id=new_id(), raw_text="nobody's")
    rig.app.state.bus.publish(SignalReceived(occurred_at=NOW, signal=stranger))
    owned = make_signal(1, id=new_id(), raw_text="the owner's")
    rig.app.state.bus.scoped(OWNER_ID).publish(SignalReceived(occurred_at=NOW, signal=owned))
    await writer.wait_idle()
    with sqlite3.connect(rig.settings.database_path) as db:
        rows = dict(db.execute("SELECT raw_text, user_id FROM signals"))
    assert rows["the owner's"] == OWNER_ID
    assert "nobody's" not in rows  # never guessed onto somebody
    assert writer.stats.failed == failed_before + 1


# --- the data layer itself ---


async def test_a_row_cannot_be_taken_over_by_writing_to_its_id(session_factory: Factory) -> None:
    from app.db.repositories._mapping import OwnershipError

    chain = make_chain(1, id=new_id())
    async with session_factory.begin() as db:
        group = await GroupRepository(db, OWNER_ID).add(make_group())
        chain = make_chain(group.id or 0, id=chain.id)
        await ChainRepository(db, OWNER_ID).upsert(chain)
    async with session_factory.begin() as db:
        with pytest.raises(OwnershipError):
            await ChainRepository(db, 2).upsert(chain)
    async with session_factory() as db:
        assert await db.scalar(select(User.id).where(User.id == 2)) == 2
        assert await ChainRepository(db, OWNER_ID).get(chain.id) is not None
        assert await ChainRepository(db, 2).get(chain.id) is None


async def test_a_group_and_its_settings_are_found_only_by_their_person(
    session_factory: Factory,
) -> None:
    async with session_factory.begin() as db:
        group = await GroupRepository(db, OWNER_ID).add(make_group())
        assert group.id is not None
        await GroupRepository(db, OWNER_ID).save_settings(make_settings(group.id))
    async with session_factory.begin() as db:
        other = GroupRepository(db, 2)
        assert await other.get(group.id) is None
        assert await other.get_settings(group.id) is None
        assert await other.list_settings() == []
        assert await other.delete(group.id) is False
        with pytest.raises(LookupError):
            await other.save_settings(make_settings(group.id))
    async with session_factory() as db:
        assert await GroupRepository(db, OWNER_ID).get_settings(group.id) is not None


async def test_the_other_person_sees_none_of_the_owners_report_rows(
    session_factory: Factory,
) -> None:
    from app.domain.enums import GroupSource
    from app.reports import queries
    from app.reports.models import ReportFilter

    async with session_factory.begin() as db:
        groups = GroupRepository(db, OWNER_ID)
        hidden = await groups.add(
            make_group(telegram_chat_id=None, source=GroupSource.SESSION, title="session")
        )
        assert hidden.id is not None
        session = await SessionRepository(db, OWNER_ID).add(make_session(group_id=hidden.id))
        chain = make_chain(hidden.id, status=ChainStatus.COMPLETED)
        await ChainRepository(db, OWNER_ID).upsert(chain)
        await TradeRepository(db, OWNER_ID).upsert(
            make_trade(
                chain.id, hidden.id, status=TradeStatus.WON, profit=Decimal("0.80"), settled_at=NOW
            )
        )

    async def trades(person: int, **extra: Any) -> int:
        async with session_factory() as db:
            flt = ReportFilter(AccountType.DEMO, user_id=person, **extra)
            return (await queries.summary(db, flt)).metrics.trades

    assert await trades(OWNER_ID) == 1
    assert await trades(2) == 0
    # the owner's trading session cannot be reached by naming its number from another account
    assert await trades(OWNER_ID, session_id=session.id) == 1
    assert await trades(2, session_id=session.id) == 0


# --- every route has a rule ---

PUBLIC = "public"  # no login needed
OWN = "own"  # a person's own things: another person gets nothing, or 404
ADMIN = "admin"  # the installation's: 403 for anybody else
SHARED = "shared"  # public data every person may use (prices, the market)

RULES: dict[tuple[str, str], str] = {
    ("GET", "/api/v1/health"): PUBLIC,
    ("POST", "/api/v1/auth/login"): PUBLIC,
    ("POST", "/api/v1/auth/logout"): PUBLIC,
    ("POST", "/api/v1/auth/setup"): PUBLIC,
    ("GET", "/api/v1/auth/state"): PUBLIC,
    ("POST", "/api/v1/auth/password"): OWN,
    ("PUT", "/api/v1/auth/profile"): OWN,
    ("POST", "/api/v1/auth/invitation/check"): PUBLIC,
    ("POST", "/api/v1/auth/invitation/accept"): PUBLIC,
    ("POST", "/api/v1/auth/reset/check"): PUBLIC,
    ("POST", "/api/v1/auth/reset/use"): PUBLIC,
    ("POST", "/api/v1/auth/forgot"): PUBLIC,
    ("GET", "/api/v1/users"): ADMIN,
    ("POST", "/api/v1/users/{user_id}/deactivate"): ADMIN,
    ("POST", "/api/v1/users/{user_id}/reactivate"): ADMIN,
    ("POST", "/api/v1/users/{user_id}/sign-out"): ADMIN,
    ("POST", "/api/v1/users/{user_id}/reset-link"): ADMIN,
    ("POST", "/api/v1/users/{user_id}/reset-link/send"): ADMIN,
    ("GET", "/api/v1/bot"): ADMIN,
    ("PUT", "/api/v1/bot/token"): ADMIN,
    ("DELETE", "/api/v1/bot/token"): ADMIN,
    ("POST", "/api/v1/users/requests/{request_id}/dismiss"): ADMIN,
    ("POST", "/api/v1/invitations"): ADMIN,
    ("GET", "/api/v1/links"): ADMIN,
    ("POST", "/api/v1/links/{link_id}/cancel"): ADMIN,
    ("GET", "/api/v1/settings"): ADMIN,
    ("PUT", "/api/v1/settings"): ADMIN,
    ("GET", "/api/v1/settings/env-logins"): ADMIN,
    ("POST", "/api/v1/settings/env-logins/import"): ADMIN,
    ("DELETE", "/api/v1/prices/{asset}"): ADMIN,
    ("GET", "/api/v1/prices"): SHARED,
    ("GET", "/api/v1/prices/assets"): SHARED,
    ("GET", "/api/v1/prices/downloads"): SHARED,
    ("POST", "/api/v1/prices/downloads"): SHARED,
    ("POST", "/api/v1/prices/downloads/{download_id}/cancel"): SHARED,
    ("GET", "/api/v1/market/candles"): SHARED,
    ("GET", "/api/v1/market/patterns"): SHARED,
    ("POST", "/api/v1/market/scan"): SHARED,
}
OWN_ROUTES = [
    ("GET", "/api/v1/account"),
    ("PUT", "/api/v1/account"),
    ("PUT", "/api/v1/account/real-trading"),
    ("GET", "/api/v1/account/telegram"),
    ("DELETE", "/api/v1/account/telegram"),
    ("POST", "/api/v1/account/telegram/connect"),
    ("GET", "/api/v1/backtests"),
    ("POST", "/api/v1/backtests"),
    ("DELETE", "/api/v1/backtests/{backtest_id}"),
    ("GET", "/api/v1/backtests/{backtest_id}"),
    ("POST", "/api/v1/backtests/{backtest_id}/cancel"),
    ("GET", "/api/v1/backtests/{backtest_id}/chains"),
    ("GET", "/api/v1/backtests/{backtest_id}/pairs"),
    ("GET", "/api/v1/backtests/{backtest_id}/replay"),
    ("GET", "/api/v1/brokers"),
    ("PUT", "/api/v1/brokers/{broker}"),
    ("GET", "/api/v1/chains"),
    ("GET", "/api/v1/chains/{chain_id}"),
    ("POST", "/api/v1/chains/{chain_id}/end"),
    ("POST", "/api/v1/chains/{chain_id}/stop-after-current"),
    ("GET", "/api/v1/deriv/assets"),
    ("POST", "/api/v1/deriv/check"),
    ("GET", "/api/v1/engine"),
    ("POST", "/api/v1/engine/restart"),
    ("POST", "/api/v1/engine/start"),
    ("POST", "/api/v1/engine/stop"),
    ("GET", "/api/v1/groups"),
    ("POST", "/api/v1/groups"),
    ("DELETE", "/api/v1/groups/{group_id}"),
    ("GET", "/api/v1/groups/{group_id}"),
    ("PUT", "/api/v1/groups/{group_id}"),
    ("POST", "/api/v1/groups/{group_id}/pause"),
    ("POST", "/api/v1/groups/{group_id}/resume"),
    ("GET", "/api/v1/groups/{group_id}/risk"),
    ("PUT", "/api/v1/groups/{group_id}/risk"),
    ("DELETE", "/api/v1/kill-switch"),
    ("POST", "/api/v1/kill-switch"),
    ("GET", "/api/v1/quotex/login"),
    ("POST", "/api/v1/quotex/login/cancel"),
    ("POST", "/api/v1/quotex/login/pin"),
    ("POST", "/api/v1/quotex/login/start"),
    ("POST", "/api/v1/quotex/logout"),
    ("GET", "/api/v1/reports/breakdown"),
    ("GET", "/api/v1/reports/depth"),
    ("GET", "/api/v1/reports/equity"),
    ("GET", "/api/v1/reports/export/breakdown.csv"),
    ("GET", "/api/v1/reports/export/trades.csv"),
    ("GET", "/api/v1/reports/summary"),
    ("GET", "/api/v1/risk"),
    ("GET", "/api/v1/risk/events"),
    ("PUT", "/api/v1/risk/limits"),
    ("GET", "/api/v1/secrets"),
    ("DELETE", "/api/v1/secrets/{name}"),
    ("PUT", "/api/v1/secrets/{name}"),
    ("GET", "/api/v1/sessions"),
    ("POST", "/api/v1/sessions"),
    ("GET", "/api/v1/sessions/runs"),
    ("GET", "/api/v1/sessions/simulations/{simulation_id}/history"),
    ("DELETE", "/api/v1/sessions/{session_id}"),
    ("GET", "/api/v1/sessions/{session_id}"),
    ("PUT", "/api/v1/sessions/{session_id}"),
    ("POST", "/api/v1/sessions/{session_id}/start"),
    ("POST", "/api/v1/sessions/{session_id}/stop"),
    ("GET", "/api/v1/signals"),
    ("GET", "/api/v1/signals/{signal_id}"),
    ("GET", "/api/v1/status"),
    ("GET", "/api/v1/telegram/chats"),
    ("GET", "/api/v1/telegram/login"),
    ("POST", "/api/v1/telegram/login/cancel"),
    ("POST", "/api/v1/telegram/login/code"),
    ("POST", "/api/v1/telegram/login/password"),
    ("POST", "/api/v1/telegram/login/resend"),
    ("POST", "/api/v1/telegram/login/start"),
    ("POST", "/api/v1/telegram/logout"),
    ("GET", "/api/v1/history"),
    ("GET", "/api/v1/trades"),
    ("GET", "/api/v1/trades/{trade_id}"),
]
RULES.update(dict.fromkeys(OWN_ROUTES, OWN))


async def test_every_route_has_a_rule_about_whose_it_is(rig: ApiRig) -> None:
    """Fails when a route is added without saying who may use it: add it to `RULES` above, and make
    sure what it reads is filtered by person (decision D-87)."""
    document = (await rig.client.get("/openapi.json")).json()
    routes = {
        (method.upper(), path)
        for path, operations in document["paths"].items()
        for method in operations
        if method in ("get", "post", "put", "delete", "patch")
    }
    assert routes - set(RULES) == set(), "routes without a rule"
    assert set(RULES) - routes == set(), "rules for routes that are gone"


# --- the health check ---


async def test_health_says_little_to_a_stranger_and_more_to_a_person(tmp_path: Path) -> None:
    async with running_api(tmp_path, seed=seed, allow_public_bind=True) as rig:
        host = {"Host": "qte.example.org"}
        stranger = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=rig.app, client=("203.0.113.5", 1)),
            base_url="http://qte.example.org",
        )
        async with stranger:
            seen = (await stranger.get(f"{API}/health")).json()
        assert seen["status"] == "ok"
        assert seen["environment"] == "" and seen["engine"]["enabled"] is False
        assert seen["writer"] is None and seen["events_published"] == 0
        assert seen["version"]
        mine = (await rig.client.get(f"{API}/health", headers=host)).json()
        assert mine["environment"] != "" and mine["writer"] is not None
        local = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=rig.app, client=("127.0.0.1", 1)),
            base_url="http://127.0.0.1",
        )
        async with local:  # the server's own check (Docker), not logged in
            assert (await local.get(f"{API}/health")).json()["writer"] is not None
