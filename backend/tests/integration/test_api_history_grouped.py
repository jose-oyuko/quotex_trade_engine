"""GET /api/v1/history: one row per opening and its recoveries, with filters and pages."""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.repositories import (
    ChainRepository,
    GroupRepository,
    SessionRepository,
    TradeRepository,
)
from app.domain.enums import AccountType, ChainStatus, Direction, Strategy, TradeStatus
from app.quotex.base import TradeOutcome
from tests.api_support import ApiRig, running_api
from tests.factories import NOW, OWNER_ID, make_chain, make_group, make_session_run, make_trade
from tests.integration.test_session_storage import add_session

Factory = async_sessionmaker[AsyncSession]
API = "/api/v1"
D = Decimal
CALL, PUT = Direction.CALL, Direction.PUT
W, L = TradeStatus.WON, TradeStatus.LOST

# The seed, oldest first:
#   minute 0   session pair 1: CALL won at once (+0.80); PUT lost, flipped, lost, won at step 3
#              (-1.00, -2.00, +4.00)                                        -> profit +1.80
#   minute 5   a Telegram group's martingale chain, REAL: lost, lost (-3.00), exhausted -> loss
#   minute 10  session pair 2: CALL won (+0.80); PUT still open            -> running


async def seed(factory: Factory) -> None:
    hidden, session = await add_session(factory)
    assert hidden.id is not None and session.id is not None
    run = make_session_run(session.id)
    async with factory.begin() as db:
        await SessionRepository(db, OWNER_ID).upsert_run(run)
        telegram = await GroupRepository(db, OWNER_ID).add(make_group())
    assert telegram.id is not None

    async def chain(
        group_id: int,
        minute: int,
        direction: Direction,
        status: ChainStatus,
        trades: list[tuple[TradeStatus, str | None]],
        **extra: Any,
    ) -> None:
        created = NOW + timedelta(minutes=minute)
        ended = None if status is ChainStatus.OPEN else created + timedelta(minutes=len(trades))
        record = make_chain(
            group_id,
            origin_direction=direction,
            status=status,
            step=len(trades) - 1,
            created_at=created,
            updated_at=created,
            ended_at=ended,
            **extra,
        )
        async with factory.begin() as db:
            await ChainRepository(db, OWNER_ID).upsert(record)
            for step, (result, profit) in enumerate(trades):
                await TradeRepository(db, OWNER_ID).upsert(
                    make_trade(
                        record.id,
                        group_id,
                        step=step,
                        direction=direction,
                        status=result,
                        profit=None if profit is None else D(profit),
                        account_type=record.account_type,
                        created_at=created + timedelta(minutes=step),
                    )
                )

    pair = {"session_run_id": run.id}
    done = ChainStatus.COMPLETED
    # the PUT is stored before the CALL: the row must still show the CALL side first
    await chain(
        hidden.id, 0, PUT, done, [(L, "-1.00"), (L, "-2.00"), (W, "4.00")], pair_no=1, **pair
    )
    await chain(hidden.id, 0, CALL, done, [(W, "0.80")], pair_no=1, **pair)
    await chain(
        telegram.id,
        5,
        CALL,
        ChainStatus.EXHAUSTED,
        [(L, "-1.00"), (L, "-2.00")],
        strategy=Strategy.MARTINGALE,
        account_type=AccountType.REAL,
    )
    await chain(hidden.id, 10, CALL, done, [(W, "0.80")], pair_no=2, **pair)
    await chain(hidden.id, 10, PUT, ChainStatus.OPEN, [(TradeStatus.OPEN, None)], pair_no=2, **pair)


async def history(rig: ApiRig, **params: Any) -> dict[str, Any]:
    response = await rig.client.get(f"{API}/history", params=params)
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


async def test_a_pair_and_its_recoveries_are_one_row_with_the_total(tmp_path: Path) -> None:
    async with running_api(tmp_path, seed=seed) as rig:
        page = await history(rig)
        assert page["total"] == 3
        running, single, first = page["items"]  # newest start first

        assert (first["outcome"], first["profit"]) == ("profit", "1.80")
        call, put = first["legs"]
        assert (call["chain"]["origin_direction"], call["profit"]) == ("call", "0.80")
        assert (put["chain"]["origin_direction"], put["profit"]) == ("put", "1.00")
        assert [t["step"] for t in put["trades"]] == [0, 1, 2]
        assert [t["status"] for t in put["trades"]] == ["lost", "lost", "won"]
        assert first["started_at"] < single["started_at"] < running["started_at"]
        assert first["ended_at"] == put["chain"]["ended_at"]

        assert (single["outcome"], single["profit"], len(single["legs"])) == ("loss", "-3.00", 1)
        assert (running["outcome"], running["ended_at"], running["profit"]) == (
            "running",
            None,
            "0.80",
        )


async def test_the_history_can_be_filtered_and_paged(tmp_path: Path) -> None:
    async with running_api(tmp_path, seed=seed) as rig:
        for params, expected in [
            ({"outcome": "profit"}, 1),
            ({"outcome": "loss"}, 1),
            ({"outcome": "running"}, 1),
            ({"outcome": "unknown"}, 0),
            ({"account_type": "demo"}, 2),
            ({"account_type": "real"}, 1),
            ({"broker": "quotex"}, 3),
            ({"broker": "deriv"}, 0),
            ({"group_id": 2}, 1),
            ({"account_type": "demo", "outcome": "loss"}, 0),
        ]:
            assert (await history(rig, **params))["total"] == expected, params

        second = await history(rig, limit=1, offset=1)
        assert second["total"] == 3 and len(second["items"]) == 1
        assert second["items"][0]["profit"] == "-3.00"
        assert (await history(rig, offset=10))["items"] == []
        bad = await rig.client.get(f"{API}/history", params={"outcome": "nope"})
        assert bad.status_code == 422


async def test_an_opposite_pair_the_engine_ran_is_one_row(tmp_path: Path) -> None:
    """The pair is not marked in the database: the engine's own chains must be recognised."""
    async with running_api(tmp_path, with_engine=True, hold_results=True) as rig:
        await rig.create_group(
            settings={"strategy": "flip_every_loss", "allow_opposite_pair": True}
        )
        adapter = rig.fakes.adapter
        adapter.script_results(TradeOutcome.LOST, TradeOutcome.WON, TradeOutcome.WON)

        async def orders(count: int) -> None:
            async def check() -> bool:
                return len(adapter.orders) == count

            await rig.eventually(check)

        rig.fakes.signal(-1001, "EURUSD CALL 1m")
        rig.fakes.signal(-1001, "EURUSD PUT 1m")
        await orders(2)
        call, put = adapter.orders
        adapter.settle(put.order_id)
        adapter.settle(call.order_id)  # the CALL lost: its recovery follows
        await orders(3)
        adapter.settle(adapter.orders[2].order_id)
        await rig.fakes.engine.manager.wait_idle(5)

        async def stored() -> bool:
            items = (await history(rig))["items"]
            return len(items) == 1 and items[0]["outcome"] != "running"

        await rig.eventually(stored)
        [entry] = (await history(rig))["items"]
        assert [leg["chain"]["origin_direction"] for leg in entry["legs"]] == ["call", "put"]
        assert [len(leg["trades"]) for leg in entry["legs"]] == [2, 1]
        total = sum(D(t["profit"]) for leg in entry["legs"] for t in leg["trades"])
        assert D(entry["profit"]) == total


# One session pair per way of ending: (CALL side, PUT side). Each side is a chain status and its
# trades' profits (None = no result).
ENDINGS: dict[str, tuple[tuple[ChainStatus, list[str | None]], ...]] = {
    "running": ((ChainStatus.COMPLETED, ["5.00"]), (ChainStatus.OPEN, [None])),
    "profit": ((ChainStatus.COMPLETED, ["0.80"]), (ChainStatus.COMPLETED, ["-1.00", "1.60"])),
    "loss": ((ChainStatus.COMPLETED, ["0.80"]), (ChainStatus.EXHAUSTED, ["-1.00", "-2.00"])),
    "even": ((ChainStatus.COMPLETED, ["1.00"]), (ChainStatus.COMPLETED, ["-1.00"])),
    "unknown": ((ChainStatus.COMPLETED, ["0.80"]), (ChainStatus.UNKNOWN, [None])),
    "not_placed": ((ChainStatus.FAILED, [None]), (ChainStatus.FAILED, [])),
}


async def seed_every_ending(factory: Factory) -> None:
    hidden, session = await add_session(factory)
    assert hidden.id is not None and session.id is not None
    run = make_session_run(session.id)
    async with factory.begin() as db:
        await SessionRepository(db, OWNER_ID).upsert_run(run)
        for number, sides in enumerate(ENDINGS.values(), start=1):
            for direction, (status, profits) in zip((CALL, PUT), sides, strict=True):
                created = NOW + timedelta(minutes=number)
                record = make_chain(
                    hidden.id,
                    origin_direction=direction,
                    status=status,
                    session_run_id=run.id,
                    pair_no=number,
                    created_at=created,
                    updated_at=created,
                )
                await ChainRepository(db, OWNER_ID).upsert(record)
                for step, profit in enumerate(profits):
                    await TradeRepository(db, OWNER_ID).upsert(
                        make_trade(
                            record.id,
                            hidden.id,
                            step=step,
                            profit=None if profit is None else D(profit),
                        )
                    )


async def test_the_filter_agrees_with_what_each_row_says(tmp_path: Path) -> None:
    """The database filters session pairs and Python names each row's ending: two writings of one
    rule, which must not drift apart."""
    async with running_api(tmp_path, seed=seed_every_ending) as rig:
        everything = (await history(rig))["items"]
        assert [e["outcome"] for e in everything] == list(reversed(ENDINGS))
        for number, name in enumerate(ENDINGS, start=1):
            page = await history(rig, outcome=name)
            assert page["total"] == 1, name
            assert page["items"][0]["outcome"] == name
            assert page["items"][0]["legs"][0]["chain"]["pair_no"] == number
