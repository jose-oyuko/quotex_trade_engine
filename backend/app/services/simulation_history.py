"""A simulation's trades as the owner reads them: one entry per pair it opened, each with its two
sides and every trade of each side (Phase 44 follow-up; the same shape as the trade history).

A simulation stores trades, not chains, so a side is rebuilt from its trades: a win ends it, losing
the last step ends it, and a loss before that either waits for its next step (the simulation is
still going) or was cut short (a price could not be read, or the simulation was stopped)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from app.domain.enums import Direction, HistoryOutcome, RunState, SimulationLegEnd
from app.domain.records import SimulationRecord, SimulationTradeRecord

ZERO = Decimal("0.00")


@dataclass(slots=True, frozen=True)
class SimulationLeg:
    origin: Direction
    trades: list[SimulationTradeRecord]  # oldest first
    profit: Decimal
    end: SimulationLegEnd


@dataclass(slots=True, frozen=True)
class SimulationEntry:
    pair_no: int
    started_at: datetime
    outcome: HistoryOutcome
    profit: Decimal
    legs: list[SimulationLeg]  # the CALL side first


def leg_end(
    trades: Sequence[SimulationTradeRecord], simulation: SimulationRecord
) -> SimulationLegEnd:
    last = trades[-1]
    if last.profit > 0:
        return SimulationLegEnd.WON
    if last.step >= simulation.max_steps:
        return SimulationLegEnd.EXHAUSTED
    if simulation.state in (RunState.RUNNING, RunState.STOPPING):
        return SimulationLegEnd.RUNNING
    return SimulationLegEnd.CUT


def entry_of(
    pair_no: int, trades: Sequence[SimulationTradeRecord], simulation: SimulationRecord
) -> SimulationEntry:
    """`trades` are the pair's, in any order."""
    ordered = sorted(trades, key=lambda t: (t.started_at, t.step))
    legs: list[SimulationLeg] = []
    for origin in (Direction.CALL, Direction.PUT):
        mine = [t for t in ordered if t.origin is origin]
        if mine:
            profit = sum((t.profit for t in mine), ZERO)
            legs.append(SimulationLeg(origin, mine, profit, leg_end(mine, simulation)))
    total = sum((leg.profit for leg in legs), ZERO)
    if any(leg.end is SimulationLegEnd.RUNNING for leg in legs):
        outcome = HistoryOutcome.RUNNING
    elif total > 0:
        outcome = HistoryOutcome.PROFIT
    else:
        outcome = HistoryOutcome.LOSS if total < 0 else HistoryOutcome.EVEN
    return SimulationEntry(pair_no, ordered[0].started_at, outcome, total, legs)
