"""Following Quotex's prices and mapping a trade onto them (decision D-93). The ticks come from
a scripted client; what Quotex really sends is only known from the live service (the shape used
here is the one pyquotex 1.1.0 itself parses)."""

from __future__ import annotations

import asyncio
import random
import time

import pytest

from app.brokers.base import PriceStream, TradePricing
from app.core.backoff import BackoffPolicy
from app.core.clock import SystemClock
from app.core.tasks import TaskSupervisor
from app.quotex import PyQuotexAdapter
from app.quotex.errors import AssetClosedError
from app.quotex.expiry import time_mode_expiry
from tests.quotex_support import ScriptedClient, World

ASSET = "EURUSD_otc"


def build(world: World, **kwargs: object) -> tuple[PyQuotexAdapter, TaskSupervisor]:
    tasks = TaskSupervisor()
    adapter = PyQuotexAdapter(
        lambda: ScriptedClient(world),
        tasks=tasks,
        clock=SystemClock(),
        monitor_interval_s=0.005,
        price_poll_s=0.002,
        backoff=BackoffPolicy(base_s=0.01, cap_s=0.05, jitter=0.0),  # a quick reconnect
        **kwargs,  # type: ignore[arg-type]
    )
    return adapter, tasks


@pytest.fixture
def world() -> World:
    w = World()
    w.add_asset(ASSET)
    return w


class Heard:
    def __init__(self) -> None:
        self.prices: list[tuple[int, float]] = []

    def __call__(self, epoch: int, price: float) -> None:
        self.prices.append((epoch, price))


async def until(condition: object, timeout_s: float = 2.0) -> None:
    async with asyncio.timeout(timeout_s):
        while not condition():  # type: ignore[operator]  # noqa: ASYNC110
            await asyncio.sleep(0.002)


async def test_the_adapter_follows_prices_and_maps_trades() -> None:
    adapter, tasks = build(World())
    assert isinstance(adapter, PriceStream)
    assert isinstance(adapter, TradePricing)
    await tasks.shutdown()


async def test_one_price_a_second_the_latest_of_it_at_the_end_of_that_second(world: World) -> None:
    adapter, tasks = build(world)
    await adapter.connect()
    heard = Heard()
    adapter.watch_prices(ASSET, heard)
    world.ticks[ASSET] = [(100.1, 5.0), (100.6, 5.2), (101.2, 5.5), (101.9, 5.6), (103.4, 6.0)]
    await until(lambda: len(heard.prices) == 2)
    # second 100 is over when a tick of a later second comes: its latest price, as of 101.0
    # second 101 likewise, as of 102.0 (second 102 had no tick); 103's is still being made
    assert heard.prices == [(101, 5.2), (102, 5.6)]
    world.ticks[ASSET].append((104.0, 6.5))
    await until(lambda: len(heard.prices) == 3)
    assert heard.prices[-1] == (104, 6.0)
    await adapter.disconnect()
    await tasks.shutdown()


async def test_prices_are_asked_for_once_and_not_again_when_an_order_already_did(
    world: World,
) -> None:
    adapter, tasks = build(world)
    await adapter.connect()
    await adapter.prepare_asset(ASSET, 300)  # the first order of the asset
    adapter.watch_prices(ASSET, Heard())
    other = "EURGBP_otc"
    world.add_asset(other)
    adapter.watch_prices(other, Heard())
    await until(lambda: (other, 60) in world.prepared)
    assert world.prepared.count((other, 60)) == 1
    assert (ASSET, 60) not in world.prepared  # already followed through the order's subscription
    await adapter.disconnect()
    await tasks.shutdown()


async def test_an_asset_that_would_not_start_is_tried_again_later(world: World) -> None:
    world.prepare_failures.append(AssetClosedError("not in the list"))
    adapter, tasks = build(world)
    await adapter.connect()
    heard = Heard()
    adapter.watch_prices(ASSET, heard)
    await asyncio.sleep(0.05)
    assert world.prepared == []  # refused, and the loop did not end
    assert adapter._price_loop is not None and not adapter._price_loop.done()
    await adapter.disconnect()
    await tasks.shutdown()


async def test_a_new_connection_starts_the_prices_again(world: World) -> None:
    adapter, tasks = build(world)
    await adapter.connect()
    heard = Heard()
    adapter.watch_prices(ASSET, heard)
    world.ticks[ASSET] = [(200.1, 1.0), (201.1, 2.0)]
    await until(lambda: heard.prices == [(201, 1.0)])
    world.connected = False  # the connection drops; a new client has a new, empty list of ticks
    world.ticks[ASSET] = []
    await until(lambda: len(world.prepared) == 2)  # the asset was followed on the new connection
    world.ticks[ASSET] = [(150.0, 9.0), (151.0, 9.5)]  # an earlier time than before is fine
    await until(lambda: (151, 9.0) in heard.prices)
    await adapter.disconnect()
    await tasks.shutdown()


async def test_the_loop_ends_with_the_last_watcher(world: World) -> None:
    adapter, tasks = build(world)
    await adapter.connect()
    stop_one = adapter.watch_prices(ASSET, Heard())
    stop_two = adapter.watch_prices(ASSET, Heard())
    loop = adapter._price_loop
    assert loop is not None
    stop_one()
    await asyncio.sleep(0.02)
    assert not loop.done()
    stop_two()
    await until(loop.done)
    await adapter.disconnect()
    await tasks.shutdown()


async def test_a_listener_that_fails_does_not_stop_the_others(world: World) -> None:
    adapter, tasks = build(world)
    await adapter.connect()
    heard = Heard()

    def broken(epoch: int, price: float) -> None:
        raise RuntimeError("boom")

    adapter.watch_prices(ASSET, broken)
    adapter.watch_prices(ASSET, heard)
    world.ticks[ASSET] = [(10.5, 1.0), (11.5, 2.0), (12.5, 3.0)]
    await until(lambda: len(heard.prices) == 2)
    await adapter.disconnect()
    await tasks.shutdown()


async def test_a_time_in_milliseconds_is_read_as_seconds(world: World) -> None:
    adapter, tasks = build(world)
    await adapter.connect()
    heard = Heard()
    adapter.watch_prices(ASSET, heard)
    world.ticks[ASSET] = [(1_730_000_000_500.0, 1.0), (1_730_000_001_500.0, 2.0)]
    await until(lambda: heard.prices == [(1_730_000_001, 1.0)])
    await adapter.disconnect()
    await tasks.shutdown()


async def test_the_difference_between_the_clocks_is_estimated_from_the_ticks(
    world: World,
) -> None:
    adapter, tasks = build(world)
    await adapter.connect()
    assert adapter.clock_offset_s == 0.0  # nothing seen yet
    adapter.watch_prices(ASSET, Heard())
    ahead = 3.0  # Quotex's clock is 3 s ahead of this PC's
    for number in range(8):
        world.ticks.setdefault(ASSET, []).append((time.time() + ahead, 1.0 + number))
        await asyncio.sleep(0.02)
    await until(lambda: adapter.clock_offset_s != 0.0)
    assert adapter.clock_offset_s == pytest.approx(ahead, abs=0.1)
    await adapter.disconnect()
    await tasks.shutdown()


async def test_a_trade_ends_at_the_next_whole_candle_in_time_mode(world: World) -> None:
    adapter, tasks = build(world)
    acked = 1_730_000_040.7  # a pair opened on the candle, acknowledged 0.7 s later
    priced = adapter.price_trade(acked, 60)
    assert priced.exit_at % 60 == 0
    assert 58 < priced.exit_at - acked < 60  # a little less than a minute: the candle's end
    assert priced.ends_at == priced.exit_at  # the clocks agree while nothing is known
    assert priced.entry_after == int(acked - 0.35) - 1
    follow_up = adapter.price_trade(priced.exit_at + 0.7, 60)
    assert follow_up.exit_at == priced.exit_at + 60
    await tasks.shutdown()


async def test_a_trade_in_the_second_half_of_a_candle_ends_a_candle_later(world: World) -> None:
    adapter, tasks = build(world)
    early = adapter.price_trade(1_730_000_040.0 + 20.7, 60)  # at :20, before the half
    late = adapter.price_trade(1_730_000_040.0 + 40.7, 60)  # at :40, after the half
    assert late.exit_at - early.exit_at == 60
    await tasks.shutdown()


async def test_in_timer_mode_a_trade_ends_a_length_after_it_was_accepted(world: World) -> None:
    adapter, tasks = build(world, time_mode="TIMER")
    priced = adapter.price_trade(1_730_000_020.9, 300)
    assert priced.exit_at == int(1_730_000_020.9 - 0.35) + 300
    await tasks.shutdown()


async def test_the_clock_difference_moves_where_the_prices_are_read(world: World) -> None:
    adapter, tasks = build(world)
    await adapter.connect()
    adapter.watch_prices(ASSET, Heard())
    for number in range(8):
        world.ticks.setdefault(ASSET, []).append((time.time() + 5.0, 1.0 + number))
        await asyncio.sleep(0.02)
    await until(lambda: adapter.clock_offset_s > 4)
    priced = adapter.price_trade(1_730_000_000.0, 60)
    assert priced.entry_after == int(1_730_000_000.0 + adapter.clock_offset_s - 0.35) - 1
    # the close time is a candle end in Quotex's time; by this PC's clock it comes earlier
    assert priced.exit_at % 60 == 0
    assert priced.ends_at == pytest.approx(priced.exit_at - adapter.clock_offset_s)
    await adapter.disconnect()
    await tasks.shutdown()


def test_the_expiry_rule_is_the_librarys() -> None:
    from pyquotex.expiration import get_expiration_time_quotex

    rng = random.Random(44)  # noqa: S311  (a test's fixed sequence)
    for _ in range(2000):
        placed = rng.randint(1_700_000_000, 1_800_000_000) + rng.random()
        for length in (30, 60, 120, 180, 300, 600, 900, 1800, 3600, 14400):
            assert time_mode_expiry(placed, length) == get_expiration_time_quotex(
                int(placed), length
            ), (placed, length)
