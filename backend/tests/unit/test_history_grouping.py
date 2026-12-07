"""Which of the signals' chains make one row of the trade history, and how a row ended
(Phase 41). Session pairs are grouped by the database: `test_api_history_grouped.py`."""

from __future__ import annotations

from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

import pytest

from app.domain.enums import ChainStatus, Direction, HistoryOutcome, Strategy
from app.domain.records import ChainHead
from app.services.history import group_chains, outcome_of
from tests.factories import NOW

CALL, PUT = Direction.CALL, Direction.PUT
DONE, OPEN = ChainStatus.COMPLETED, ChainStatus.OPEN


def at(seconds: int) -> datetime:
    return NOW + timedelta(seconds=seconds)


def head(start: int, end: int | None = 60, direction: Direction = CALL, **extra: Any) -> ChainHead:
    fields: dict[str, Any] = {
        "id": uuid4(),
        "group_id": 1,
        "asset": "EURUSD",
        "origin_direction": direction,
        "strategy": Strategy.FLIP_EVERY_LOSS,
        "status": OPEN if end is None else DONE,
        "created_at": at(start),
        "ended_at": None if end is None else at(end),
    }
    return ChainHead(**{**fields, **extra})


def ids(groups: list[list[ChainHead]]) -> list[list[UUID]]:
    return [[h.id for h in group] for group in groups]


def test_single_chains_come_back_newest_start_first() -> None:
    a, b = head(0), head(500)
    assert ids(group_chains([a, b])) == [[b.id], [a.id]]


def test_an_opposite_signal_while_the_first_runs_joins_it() -> None:
    call = head(0, 100, CALL)
    put = head(30, 60, PUT)
    again = head(70, 90, PUT)  # the first PUT ended; the CALL is still running: paired again
    assert ids(group_chains([call, put, again])) == [[call.id, put.id, again.id]]


@pytest.mark.parametrize(
    ("later", "why"),
    [
        (head(100, 120, PUT), "the first had ended at that moment"),
        (head(30, 60, CALL), "the same direction"),
        (head(30, 60, PUT, asset="GBPUSD"), "another asset"),
        (head(30, 60, PUT, group_id=2), "another group"),
        (head(30, 60, PUT, strategy=Strategy.MARTINGALE), "martingale runs every signal alone"),
    ],
)
def test_what_does_not_make_an_opposite_pair(later: ChainHead, why: str) -> None:
    first = head(0, 100, CALL)
    assert ids(group_chains([first, later])) == [[later.id], [first.id]], why


@pytest.mark.parametrize("ends_at_once_first", [True, False])
def test_two_that_start_in_one_instant_are_a_pair_even_if_one_ends_in_it(
    ends_at_once_first: bool,
) -> None:
    """The clock can give both sides, and the end of one, the same time (Windows ticks are coarse);
    which of the two the database returns first is chance."""
    brief, long = head(0, 0, PUT), head(0, 60, CALL)
    heads = [brief, long] if ends_at_once_first else [long, brief]
    assert ids(group_chains(heads)) == [[h.id for h in heads]]


def test_a_chain_still_running_can_be_joined() -> None:
    call, put = head(0, None, CALL), head(500, None, PUT)
    assert ids(group_chains([call, put])) == [[call.id, put.id]]


@pytest.mark.parametrize(
    ("statuses", "profit", "results", "outcome"),
    [
        ([DONE, OPEN], "5.00", 3, HistoryOutcome.RUNNING),
        ([DONE, ChainStatus.UNKNOWN], "0.80", 2, HistoryOutcome.UNKNOWN),
        ([ChainStatus.FAILED], "0.00", 0, HistoryOutcome.NOT_PLACED),
        ([DONE, DONE], "0.60", 3, HistoryOutcome.PROFIT),
        ([DONE, ChainStatus.EXHAUSTED], "-4.20", 5, HistoryOutcome.LOSS),
        ([DONE], "0.00", 1, HistoryOutcome.EVEN),
        # one side was refused, the other traded: the money says how it ended
        ([DONE, ChainStatus.FAILED], "-1.00", 1, HistoryOutcome.LOSS),
    ],
)
def test_how_a_row_ended(
    statuses: list[ChainStatus], profit: str, results: int, outcome: HistoryOutcome
) -> None:
    assert outcome_of(statuses, Decimal(profit), results) is outcome
