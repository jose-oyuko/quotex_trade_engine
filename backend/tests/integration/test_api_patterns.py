"""/api/v1/patterns: the owner's named custom patterns (Phase 45, D-93)."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.api_support import running_api

API = "/api/v1/patterns"
FOUR = [False, True, False, False]  # buy, sell, buy, buy


async def test_a_pattern_can_be_saved_read_listed_renamed_and_deleted(tmp_path: Path) -> None:
    async with running_api(tmp_path) as rig:
        response = await rig.client.post(API, json={"name": "My four steps", "pattern": FOUR})
        assert response.status_code == 201, response.text
        created = response.json()
        assert created["name"] == "My four steps" and created["pattern"] == FOUR
        assert created["id"] > 0

        listed = (await rig.client.get(API)).json()
        assert [one["name"] for one in listed] == ["My four steps"]

        renamed = await rig.client.put(
            f"{API}/{created['id']}",
            json={"name": "Mirror", "pattern": [False, True, False, True]},
        )
        assert renamed.status_code == 200, renamed.text
        assert renamed.json()["name"] == "Mirror"
        assert renamed.json()["pattern"] == [False, True, False, True]

        assert (await rig.client.delete(f"{API}/{created['id']}")).status_code == 204
        assert (await rig.client.get(API)).json() == []
        assert (await rig.client.delete(f"{API}/{created['id']}")).status_code == 404


async def test_a_saved_pattern_needs_a_name_and_a_direction_per_trade(tmp_path: Path) -> None:
    async with running_api(tmp_path) as rig:
        no_name = await rig.client.post(API, json={"name": "  ", "pattern": FOUR})
        assert no_name.status_code == 422, no_name.text
        first = await rig.client.post(API, json={"name": "Wrong", "pattern": [True, False]})
        assert first.status_code == 422 and "first trade" in first.text
        one_trade = await rig.client.post(API, json={"name": "One", "pattern": [False]})
        assert one_trade.status_code == 422, one_trade.text


async def test_two_patterns_cannot_share_a_name(tmp_path: Path) -> None:
    async with running_api(tmp_path) as rig:
        assert (
            await rig.client.post(API, json={"name": "Mine", "pattern": FOUR})
        ).status_code == 201
        twice = await rig.client.post(API, json={"name": "Mine", "pattern": FOUR})
        assert twice.status_code == 409, twice.text
        assert twice.json()["error"]["code"] == "pattern_exists"


@pytest.mark.parametrize("pattern", [[False, True, False], [False, True, False, False, True]])
async def test_a_pattern_of_any_length_from_two_to_twenty_one_trades(
    tmp_path: Path, pattern: list[bool]
) -> None:
    async with running_api(tmp_path) as rig:
        response = await rig.client.post(API, json={"name": "Other", "pattern": pattern})
        assert response.status_code == 201, response.text
        assert response.json()["pattern"] == pattern
