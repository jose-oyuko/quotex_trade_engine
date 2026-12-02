"""Several people's engines in one application (decision D-87, Phase 35).

Each person has their own engine on their own fake broker and fake Telegram. What one person does,
or what goes wrong with their engine, is theirs alone: their signals become orders on their broker
only, stopping or killing or breaking one engine leaves the others trading, a restart brings every
engine back, and the number of engines running at once has a limit.
"""

from __future__ import annotations

import asyncio
import itertools
import statistics
from collections.abc import AsyncIterator
from pathlib import Path

import pytest

from app.brokers.base import OrderAck
from app.core.config import Settings
from app.core.tasks import TaskSupervisor
from app.engine.engine import Engine
from app.events.bus import EventBus
from app.events.types import TradeOpened
from tests.api_support import (
    OWNER_PASSWORD,
    ApiRig,
    FakeParts,
    Person,
    add_person,
    fake_builder,
    group_body,
    running_api,
)
from tests.factories import OWNER_ID

API = "/api/v1"
CHAT = -1001  # both people follow the same chat: one group each
SIGNAL_NUMBERS = itertools.count(1)


async def eventually_orders(parts: FakeParts, count: int) -> None:
    for _ in range(600):
        if len(parts.adapter.orders) >= count:
            return
        await asyncio.sleep(0.01)
    raise AssertionError(f"expected {count} orders, got {len(parts.adapter.orders)}")


async def quiet() -> None:
    """Long enough for an engine that was going to place an order to have done it."""
    await asyncio.sleep(0.3)


async def start_engine_of(rig: ApiRig, person: Person) -> FakeParts:
    response = await person.client.post(f"{API}/engine/start")
    assert response.status_code == 200, response.text
    parts = rig.parts_of(person.id)
    assert await parts.engine.listener.wait_until_connected(2)
    return parts


@pytest.fixture
async def duo(tmp_path: Path) -> AsyncIterator[tuple[ApiRig, FakeParts, Person, FakeParts]]:
    """The owner (their engine started with the application) and a second person (theirs started
    by them), each following the same Telegram chat with a group of their own."""
    async with running_api(tmp_path, with_engine=True) as rig:
        await rig.create_group()
        async with add_person(rig) as bob:
            created = await bob.client.post(f"{API}/groups", json=group_body())
            assert created.status_code == 201, created.text
            bobs = await start_engine_of(rig, bob)
            yield rig, rig.parts_of(OWNER_ID), bob, bobs


# --- side by side ---


async def test_each_persons_signals_become_orders_on_their_own_broker_only(
    duo: tuple[ApiRig, FakeParts, Person, FakeParts],
) -> None:
    rig, alice, bob, bobs = duo
    assert (
        alice is not bobs and alice.adapter is not bobs.adapter and alice.source is not bobs.source
    )

    alice.signal(CHAT, "EURUSD CALL 1m")  # the owner's Telegram hears it
    await eventually_orders(alice, 1)
    await quiet()
    assert len(bobs.adapter.orders) == 0  # the other person's broker never sees it

    bobs.signal(CHAT, "GBPUSD PUT 1m")
    await eventually_orders(bobs, 1)
    await quiet()
    assert len(alice.adapter.orders) == 1

    alice.signal(CHAT, "USDJPY CALL 1m")  # at the same moment
    bobs.signal(CHAT, "AUDUSD CALL 1m")
    await eventually_orders(alice, 2)
    await eventually_orders(bobs, 2)
    assert {o.asset for o in alice.adapter.orders} == {"EURUSD", "USDJPY"}
    assert {o.asset for o in bobs.adapter.orders} == {"GBPUSD", "AUDUSD"}

    # and each person's pages hold only their own trades
    await rig.eventually(lambda: _has_trades(rig.client, 2))
    await rig.eventually(lambda: _has_trades(bob.client, 2))
    for client, assets in ((rig.client, {"EURUSD", "USDJPY"}), (bob.client, {"GBPUSD", "AUDUSD"})):
        trades = (await client.get(f"{API}/trades")).json()["items"]
        assert {t["asset"] for t in trades} == assets


async def _has_trades(client, count: int) -> bool:  # type: ignore[no-untyped-def]
    return int((await client.get(f"{API}/trades")).json()["total"]) >= count


# --- one engine stops, is killed or breaks: the other trades on ---


async def test_stopping_one_engine_leaves_the_other_trading(
    duo: tuple[ApiRig, FakeParts, Person, FakeParts],
) -> None:
    rig, alice, bob, bobs = duo
    stopped = await bob.client.post(f"{API}/engine/stop")
    assert stopped.status_code == 200 and stopped.json()["state"] == "stopped"
    assert (await rig.client.get(f"{API}/engine")).json()["state"] == "running"

    alice.signal(CHAT, "EURUSD CALL 1m")
    await eventually_orders(alice, 1)
    await quiet()
    assert len(bobs.adapter.orders) == 0
    assert rig.ws.trading is not None and rig.app.state.workspaces.peek(bob.id).trading is None


async def test_a_kill_switch_stops_only_its_own_persons_orders(
    duo: tuple[ApiRig, FakeParts, Person, FakeParts],
) -> None:
    rig, alice, bob, bobs = duo
    assert (await bob.client.post(f"{API}/kill-switch")).status_code == 200

    bobs.signal(CHAT, "GBPUSD PUT 1m")
    alice.signal(CHAT, "EURUSD CALL 1m")
    await eventually_orders(alice, 1)
    await quiet()
    assert len(bobs.adapter.orders) == 0  # blocked by their own switch
    controls = (await rig.client.get(f"{API}/risk")).json()["controls"]
    assert controls["kill_switch"] is False  # the owner's is untouched


async def test_a_failure_in_one_engine_does_not_reach_the_other(
    duo: tuple[ApiRig, FakeParts, Person, FakeParts],
) -> None:
    rig, alice, _bob, bobs = duo

    async def broken(*args: object, **kwargs: object) -> OrderAck:
        raise RuntimeError("the broker library broke")

    bobs.adapter.place_order = broken  # type: ignore[method-assign]
    bobs.signal(CHAT, "GBPUSD PUT 1m")
    alice.signal(CHAT, "EURUSD CALL 1m")
    await eventually_orders(alice, 1)
    await quiet()

    assert len(alice.adapter.orders) == 1
    assert (await rig.client.get(f"{API}/engine")).json()["state"] == "running"
    assert rig.ws.controller.error is None
    # the owner goes on trading
    alice.signal(CHAT, "USDJPY CALL 1m")
    await eventually_orders(alice, 2)


# --- a restart brings everybody back ---


async def test_a_restart_recovers_every_engine_and_nobody_gets_anothers_data(
    tmp_path: Path,
) -> None:
    async with running_api(tmp_path, with_engine=True, hold_results=True) as rig:
        await rig.create_group()
        async with add_person(rig) as bob:
            assert (await bob.client.post(f"{API}/groups", json=group_body())).status_code == 201
            bobs = await start_engine_of(rig, bob)
            rig.parts_of(OWNER_ID).signal(CHAT, "EURUSD CALL 1m")  # a trade left open for each
            bobs.signal(CHAT, "GBPUSD PUT 1m")
            await eventually_orders(rig.parts_of(OWNER_ID), 1)
            await eventually_orders(bobs, 1)
            bob_id = bob.id
            await rig.eventually(lambda: _has_trades(rig.client, 1))
            await rig.eventually(lambda: _has_trades(bob.client, 1))

    async with running_api(tmp_path, with_engine=True, hold_results=True) as again:
        # both engines came back with the application, each from its own person's data
        for person_id in (OWNER_ID, bob_id):
            workspace = again.app.state.workspaces.peek(person_id)
            assert workspace is not None and workspace.trading is not None, person_id
        assert {p.user_id for p in again.parts} == {OWNER_ID, bob_id}
        mine = (await again.client.get(f"{API}/chains")).json()
        assert mine["total"] == 1 and mine["items"][0]["asset"] == "EURUSD"
        async with add_person_again(again, bob_id) as theirs:
            chains = (await theirs.get(f"{API}/chains")).json()
            assert chains["total"] == 1 and chains["items"][0]["asset"] == "GBPUSD"


def add_person_again(rig: ApiRig, person_id: int):  # type: ignore[no-untyped-def]
    """The second person logging in again after the restart (their account is in the database)."""
    import contextlib

    import httpx

    from tests.api_support import BASE_URL

    @contextlib.asynccontextmanager
    async def login():  # type: ignore[no-untyped-def]
        transport = httpx.ASGITransport(app=rig.app, client=("127.0.0.1", 2000 + person_id))
        async with httpx.AsyncClient(transport=transport, base_url=BASE_URL) as client:
            response = await client.post(
                f"{API}/auth/login",
                json={"username": "other", "password": "another good password"},
            )
            assert response.status_code == 200, response.text
            yield client

    return login()


# --- real money is each person's own decision ---


async def test_real_money_needs_the_persons_own_password_and_changes_nothing_for_others(
    duo: tuple[ApiRig, FakeParts, Person, FakeParts],
) -> None:
    rig, alice, bob, _bobs = duo
    with_owners_password = await bob.client.put(
        f"{API}/account/real-trading", json={"allowed": True, "password": OWNER_PASSWORD}
    )
    assert with_owners_password.status_code == 401, with_owners_password.text
    assert (await bob.client.get(f"{API}/account")).json()["real_trading_allowed"] is False

    allowed = await bob.client.put(
        f"{API}/account/real-trading", json={"allowed": True, "password": bob.password}
    )
    assert allowed.status_code == 200 and allowed.json()["real_trading_allowed"] is True
    assert (await bob.client.get(f"{API}/account")).json()["real_trading_allowed"] is True
    # nothing changed for the owner: still demo, still not allowed, and no consent was asked of them
    assert (await rig.client.get(f"{API}/account")).json() == {
        "account_type": "demo",
        "real_trading_allowed": False,
    }
    assert rig.ws.controller.real_allowed is False
    assert alice.engine.account_type.value == "demo"


# --- the limit on running engines ---


async def test_one_more_engine_than_the_limit_is_refused_with_a_sentence(tmp_path: Path) -> None:
    async with (
        running_api(tmp_path, with_engine=True, max_running_engines=1) as rig,
        add_person(rig) as bob,
    ):
        refused = await bob.client.post(f"{API}/engine/start")
        assert refused.status_code == 409
        error = refused.json()["error"]
        assert error["code"] == "engine_limit_reached"
        assert "at most 1 engines" in error["message"]
        assert "MAX_RUNNING_ENGINES" in error["message"]
        state = (await bob.client.get(f"{API}/engine")).json()
        assert state["state"] == "failed" and "at most 1" in state["error"]
        assert rig.app.state.workspaces.peek(bob.id).trading is None
        assert len(rig.parts) == 1  # no second engine was even built

        # room again when the owner stops theirs; then it is the owner who is refused
        assert (await rig.client.post(f"{API}/engine/stop")).status_code == 200
        assert (await bob.client.post(f"{API}/engine/start")).status_code == 200
        assert (await rig.client.post(f"{API}/engine/start")).status_code == 409
        # restarting your own engine never counts it twice
        assert (await bob.client.post(f"{API}/engine/restart")).status_code == 200


async def test_two_starts_at_once_cannot_both_get_the_last_place(tmp_path: Path) -> None:
    async with (
        running_api(tmp_path, with_engine=True, max_running_engines=2) as rig,
        add_person(rig, "bob") as bob,
        add_person(rig, "carol") as carol,
    ):
        answers = await asyncio.gather(
            bob.client.post(f"{API}/engine/start"), carol.client.post(f"{API}/engine/start")
        )
        assert sorted(a.status_code for a in answers) == [200, 409]
        assert rig.app.state.workspaces.running_engines() == 2


async def test_at_start_up_only_as_many_engines_as_the_limit_come_back(tmp_path: Path) -> None:
    async with (
        running_api(tmp_path, with_engine=True, max_running_engines=2) as rig,
        add_person(rig) as bob,
    ):
        await start_engine_of(rig, bob)
        bob_id = bob.id
    async with running_api(tmp_path, with_engine=True, max_running_engines=1) as again:
        registry = again.app.state.workspaces
        first, second = registry.peek(OWNER_ID), registry.peek(bob_id)
        assert first.trading is not None  # the owner's was first
        assert second.trading is None and second.controller.state.value == "failed"
        assert "at most 1" in (second.controller.error or "")
        assert (
            second.controller.desired is True
        )  # still wanted: it will come back when there is room


# --- no leaks from the installation to a person who stored nothing ---


async def test_the_settings_of_the_server_are_the_admins_logins_nobody_elses(
    tmp_path: Path,
) -> None:
    parts: list[FakeParts] = []
    seen: dict[int, Settings] = {}
    make = fake_builder(parts)

    def build(settings: Settings, bus: EventBus, tasks: TaskSupervisor) -> Engine:
        seen[getattr(bus, "user_id", 0)] = settings
        return make(settings, bus, tasks)

    async with (
        running_api(
            tmp_path,
            with_engine=True,
            builder=build,
            quotex_email="admin@example.com",
            quotex_password="admins-quotex-password",
            deriv_app_id="1234",
            deriv_token_demo="admins-deriv-token",
        ) as rig,
        add_person(rig) as bob,
    ):
        assert (await bob.client.post(f"{API}/engine/start")).status_code == 200
        mine, theirs = seen[OWNER_ID], seen[bob.id]
        assert mine.quotex_email is not None
        assert mine.quotex_email.get_secret_value() == "admin@example.com"
        assert theirs.quotex_email is None and theirs.quotex_password is None
        assert theirs.deriv_app_id is None and theirs.deriv_token_demo is None
        assert theirs.data_dir != mine.data_dir  # not the folder with the installation's sessions
        # and their engine page says what they lack, not that the server has it
        theirs_page = (await bob.client.get(f"{API}/engine")).json()["logins"]
        owners_page = (await rig.client.get(f"{API}/engine")).json()["logins"]
        assert {i["label"]: i["source"] for i in theirs_page}["Quotex email"] == "missing"
        assert {i["label"]: i["source"] for i in theirs_page}["Deriv app id"] == "missing"
        assert {i["label"]: i["source"] for i in owners_page}["Quotex email"] == ".env"
        assert {i["label"]: i["source"] for i in owners_page}["Deriv app id"] == ".env"


# --- speed: a second busy engine does not slow the first ---


async def signal_to_order_ms(rig: ApiRig, together: bool, rounds: int) -> list[float]:
    """The owner's signal-to-order times (the engine's own clock stamps on each trade), with the
    second person's engine idle or taking a signal at the very same moment."""
    owner, other = rig.parts_of(OWNER_ID), rig.parts_of(rig.other_id)  # type: ignore[attr-defined]
    seen: list[float] = []
    subscription = rig.app.state.bus.subscribe(TradeOpened, user_id=OWNER_ID, name="bench")
    assets = ("EURUSD", "GBPUSD", "USDJPY", "AUDUSD")
    for _ in range(rounds):
        before_a, before_b = len(owner.adapter.orders), len(other.adapter.orders)
        n = next(SIGNAL_NUMBERS)  # a trade length of its own: the same signal twice is a duplicate
        asset = assets[n % len(assets)]
        owner.signal(CHAT, f"{asset} CALL {60 + n}s")
        if together:
            other.signal(CHAT, f"{asset} PUT {60 + n}s")
        await eventually_orders(owner, before_a + 1)
        if together:
            await eventually_orders(other, before_b + 1)
        await owner.engine.manager.wait_idle(5)  # the chain is over before its asset is used again
        await other.engine.manager.wait_idle(5)
    while (event := subscription.get_nowait()) is not None:
        trade = event.trade  # type: ignore[attr-defined]
        if trade.t_msg_received_ns is not None and trade.t_order_sent_ns is not None:
            seen.append((trade.t_order_sent_ns - trade.t_msg_received_ns) / 1e6)
    rig.app.state.bus.unsubscribe(subscription)
    return seen


async def test_a_second_busy_engine_does_not_slow_the_first(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    async with running_api(tmp_path, with_engine=True) as rig:
        await rig.create_group()
        async with add_person(rig) as bob:
            assert (await bob.client.post(f"{API}/groups", json=group_body())).status_code == 201
            await start_engine_of(rig, bob)
            rig.other_id = bob.id  # type: ignore[attr-defined]
            await signal_to_order_ms(rig, together=False, rounds=8)  # warm up
            alone = await signal_to_order_ms(rig, together=False, rounds=40)
            both = await signal_to_order_ms(rig, together=True, rounds=40)
    assert alone and both
    one, two = statistics.median(alone), statistics.median(both)
    with capsys.disabled():
        print(
            f"\n[benchmark] signal -> order, median over {len(alone)} / {len(both)} trades: "
            f"{one:.2f} ms with one engine busy, {two:.2f} ms with two busy "
            f"(worst {max(alone):.2f} / {max(both):.2f} ms)"
        )
    # generous: a regression that makes engines wait for each other would be many times slower
    assert two <= one * 3 + 5, (one, two)
