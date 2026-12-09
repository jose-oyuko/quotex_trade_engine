"""A simulation's trades grouped the way the trade history is: pairs, sides, steps."""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

import pytest

from app.domain.enums import Direction, HistoryOutcome, RunState, SimulationLegEnd
from app.domain.ids import new_id
from app.services.simulation_history import entry_of
from tests.factories import NOW, make_simulation, make_simulation_trade

D = Decimal


def trade(origin: Direction, step: int, profit: str, after_s: int = 0, pair: int = 1):  # type: ignore[no-untyped-def]
    return make_simulation_trade(
        new_id(),
        pair_no=pair,
        origin=origin,
        direction=origin,
        step=step,
        profit=D(profit),
        started_at=NOW + timedelta(seconds=after_s),
    )


def sim(state: RunState = RunState.ENDED, max_steps: int = 2):  # type: ignore[no-untyped-def]
    return make_simulation(new_id(), state=state, max_steps=max_steps)


def test_a_pair_has_its_call_side_first_and_each_sides_steps_in_order() -> None:
    trades = [
        trade(Direction.PUT, 1, "-2.00", 62),
        trade(Direction.PUT, 0, "-1.00", 0),
        trade(Direction.CALL, 0, "0.88", 1),
    ]
    entry = entry_of(1, trades, sim())
    assert [leg.origin for leg in entry.legs] == [Direction.CALL, Direction.PUT]
    assert [t.step for t in entry.legs[1].trades] == [0, 1]
    assert entry.started_at == NOW
    assert (entry.profit, entry.outcome) == (D("-2.12"), HistoryOutcome.LOSS)
    assert entry.legs[0].end is SimulationLegEnd.WON


@pytest.mark.parametrize(
    ("steps", "state", "end"),
    [
        (["0.88"], RunState.ENDED, SimulationLegEnd.WON),
        (["-1.00", "0.88"], RunState.ENDED, SimulationLegEnd.WON),
        (["-1.00", "-2.00", "-3.00"], RunState.ENDED, SimulationLegEnd.EXHAUSTED),
        (["-1.00", "-2.00", "-3.00"], RunState.RUNNING, SimulationLegEnd.EXHAUSTED),
        (["-1.00"], RunState.RUNNING, SimulationLegEnd.RUNNING),
        (["-1.00"], RunState.STOPPING, SimulationLegEnd.RUNNING),
        (["-1.00"], RunState.ENDED, SimulationLegEnd.CUT),
    ],
)
def test_how_a_side_ended_is_read_from_its_last_trade(
    steps: list[str], state: RunState, end: SimulationLegEnd
) -> None:
    trades = [trade(Direction.CALL, n, p, n * 60) for n, p in enumerate(steps)]
    assert entry_of(1, trades, sim(state)).legs[0].end is end


def test_a_pair_is_running_while_one_side_waits_for_its_next_step() -> None:
    trades = [trade(Direction.CALL, 0, "0.88"), trade(Direction.PUT, 0, "-1.00")]
    entry = entry_of(1, trades, sim(RunState.RUNNING))
    assert entry.outcome is HistoryOutcome.RUNNING
    assert entry_of(1, trades, sim(RunState.ENDED)).outcome is HistoryOutcome.LOSS


def test_a_pair_that_won_more_than_it_lost_is_a_profit_and_a_tie_is_even() -> None:
    won = [trade(Direction.CALL, 0, "0.88"), trade(Direction.PUT, 1, "0.88", 60)]
    assert entry_of(1, won, sim()).outcome is HistoryOutcome.PROFIT
    even = [trade(Direction.CALL, 0, "1.00"), trade(Direction.PUT, 0, "-1.00")]
    assert entry_of(1, even, sim()).outcome is HistoryOutcome.EVEN
