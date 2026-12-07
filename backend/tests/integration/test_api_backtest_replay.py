"""/api/v1/backtests/{id}/replay (Phase 40): a stretch of a finished run for the Replay page:
the candles, what the detector found, when pairs could open, and the chains that started in it."""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from tests.api_support import ApiRig, running_api
from tests.integration.test_api_backtests import API, DAY, body, download, finished

FROM = f"{DAY}T10:00:00Z"
TO = f"{DAY}T10:30:00Z"


def at(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


async def two_runs(rig: ApiRig) -> dict[str, Any]:
    """Always-on and after-a-breakout, side by side, on 10:00-10:30 (the same prices)."""
    await download(rig, f"{DAY}T07:50:00Z", f"{DAY}T11:30:00Z")
    setup = body(
        strategies=[{"strategy": "martingale", "max_steps": 2, "multipliers": ["2", "4"]}],
        opens=["window", "breakout"],
        market={"pattern": "alternating", "candles": 3, "breakout_candles": 1},
        trend_max_candles=10,
    )
    started = await rig.client.post(f"{API}/backtests", json=setup)
    assert started.status_code == 202, started.text
    result = await finished(rig, started.json()["id"])
    assert result["state"] == "done", result["error"]
    return result


async def replay(rig: ApiRig, backtest: int, run: int, start: str, end: str) -> dict[str, Any]:
    response = await rig.client.get(
        f"{API}/backtests/{backtest}/replay", params={"run": run, "start": start, "end": end}
    )
    assert response.status_code == 200, response.text
    found: dict[str, Any] = response.json()
    return found


async def test_the_stretch_holds_the_candles_the_findings_and_the_chains(tmp_path: Path) -> None:
    async with running_api(tmp_path) as rig:
        result = await two_runs(rig)
        always, after = result["summary"]["strategies"]
        view = await replay(rig, result["id"], 1, FROM, TO)

        assert (view["asset"], view["length"], view["opens"]) == ("1HZ75V", 60, "breakout")
        assert view["rules"]["pattern"] == "alternating" and view["trend_max_candles"] == 10
        starts = [at(c["start"]) for c in view["candles"]]
        assert len(starts) == 30 and starts == sorted(starts)
        assert starts[0] == at(FROM) and starts[-1] == at(TO) - timedelta(minutes=1)

        # every chain of the run that started in the stretch, and no others
        assert view["chains_total"] == after["chains"] == len(view["chains"])
        assert all(c["strategy"] == 1 for c in view["chains"])
        assert all(at(FROM) <= at(c["started"]) < at(TO) for c in view["chains"])
        assert view["chains"] and view["chains"][0]["trades"]

        # always-on: the whole session window
        every = await replay(rig, result["id"], 0, FROM, TO)
        assert every["opens"] == "window"
        assert [(at(s["start"]), at(s["end"])) for s in every["on"]] == [(at(FROM), at(TO))]
        assert every["chains_total"] == always["chains"]


async def test_trading_is_on_only_after_a_breakout_is_known_and_pairs_open_inside_it(
    tmp_path: Path,
) -> None:
    async with running_api(tmp_path) as rig:
        result = await two_runs(rig)
        view = await replay(rig, result["id"], 1, FROM, TO)
        spans = [(at(s["start"]), at(s["end"])) for s in view["on"]]
        assert spans == sorted(spans)
        assert all(at(FROM) <= a < b <= at(TO) for a, b in spans)
        known = [
            at(c["breakout"]["known"]) for c in view["consolidations"] if c["breakout"] is not None
        ]
        for a, _ in spans:
            assert any(k <= a for k in known), "a span began before any breakout was known"
        for chain in view["chains"]:
            opened = at(chain["started"])
            assert any(a <= opened < b + timedelta(seconds=5) for a, b in spans), chain["started"]


async def test_two_halves_hold_every_chain_once(tmp_path: Path) -> None:
    async with running_api(tmp_path) as rig:
        result = await two_runs(rig)
        middle = f"{DAY}T10:15:00Z"
        first = await replay(rig, result["id"], 0, FROM, middle)
        second = await replay(rig, result["id"], 0, middle, TO)
        whole = await replay(rig, result["id"], 0, FROM, TO)
        assert [c["seq"] for c in first["chains"] + second["chains"]] == [
            c["seq"] for c in whole["chains"]
        ]
        assert first["chains"] and second["chains"]


async def test_a_stretch_that_cannot_be_shown_is_refused(tmp_path: Path) -> None:
    async with running_api(tmp_path) as rig:
        result = await two_runs(rig)
        url = f"{API}/backtests/{result['id']}/replay"

        async def refused(**params: str | int) -> str:
            response = await rig.client.get(
                url, params={"run": 0, "start": FROM, "end": TO, **params}
            )
            assert response.status_code == 422, (params, response.text)
            assert response.json()["error"]["code"] == "invalid_backtest"
            return str(response.json()["error"]["message"])

        assert "has 2 runs" in await refused(run=2)
        assert "must come after" in await refused(end=FROM)
        assert "At most 24 hours" in await refused(end="2023-11-16T10:30:00Z")
        assert "time zone" in await refused(start="2023-11-15T10:00:00")
        missing = await rig.client.get(
            f"{API}/backtests/999/replay", params={"start": FROM, "end": TO}
        )
        assert missing.status_code == 404


async def test_a_backtest_that_is_not_finished_has_nothing_to_replay(tmp_path: Path) -> None:
    async with running_api(tmp_path) as rig:
        await download(rig, f"{DAY}T09:50:00Z", f"{DAY}T11:30:00Z")
        started = await rig.client.post(f"{API}/backtests", json=body())
        backtest = started.json()["id"]
        response = await rig.client.get(
            f"{API}/backtests/{backtest}/replay", params={"start": FROM, "end": TO}
        )
        if response.status_code == 422:  # still running, as it usually is a moment after the start
            assert "not finished" in response.json()["error"]["message"]
        await finished(rig, backtest)


async def test_rounds_without_a_pair_say_why_and_match_the_backtests_own_count(
    tmp_path: Path,
) -> None:
    """With one pair allowed open, most rounds of a pair-at-every-candle run are skipped: the
    replay lists them with the reason, and their number is the backtest's own `skipped_rounds`."""
    async with running_api(tmp_path) as rig:
        await download(rig, f"{DAY}T09:50:00Z", f"{DAY}T11:30:00Z")
        setup = body(
            strategies=[{"strategy": "martingale", "max_steps": 2, "multipliers": ["2", "4"]}],
            max_open_pairs=1,
        )
        started = await rig.client.post(f"{API}/backtests", json=setup)
        result = await finished(rig, started.json()["id"])
        assert result["state"] == "done", result["error"]
        counted = result["summary"]["strategies"][0]["skipped_rounds"]
        assert counted > 0
        view = await replay(rig, result["id"], 0, FROM, TO)
        assert (view["mode"], view["max_open_pairs"]) == ("every_candle", 1)
        assert view["skipped"] and all(k["reason"] == "limit" for k in view["skipped"])
        assert sum(k["rounds"] for k in view["skipped"]) == counted
        assert all(k["open"] >= 1 for k in view["skipped"])
        # a stretch that starts later still knows the pairs that were running when it began
        later = await replay(rig, result["id"], 0, f"{DAY}T10:10:00Z", TO)
        assert later["skipped"] and later["skipped"][0]["open"] >= 1


async def test_a_sequential_run_has_no_skipped_rounds(tmp_path: Path) -> None:
    async with running_api(tmp_path) as rig:
        await download(rig, f"{DAY}T09:50:00Z", f"{DAY}T11:30:00Z")
        started = await rig.client.post(f"{API}/backtests", json=body(mode="sequential"))
        result = await finished(rig, started.json()["id"])
        assert result["state"] == "done", result["error"]
        view = await replay(rig, result["id"], 0, FROM, TO)
        assert view["mode"] == "sequential" and view["skipped"] == []
