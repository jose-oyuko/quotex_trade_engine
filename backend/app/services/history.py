"""The trade history as the owner reads it: one entry per opening and everything that followed
(Phase 41).

An entry is usually one stored chain. It holds two or more when the trades were opened to run
together: a trading session's pair (a CALL and a PUT, D-71), or a flip group's opposite pair
(D-70). Nothing here changes what is stored."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.repositories import ChainRepository, TradeRepository
from app.domain.enums import (
    ACTIVE_CHAIN_STATUSES,
    AccountType,
    Broker,
    ChainStatus,
    Direction,
    HistoryOutcome,
)
from app.domain.records import ChainHead, ChainRecord, SessionPair, TradeRecord
from app.engine.strategies import FLIP_STRATEGIES

ZERO = Decimal("0.00")


@dataclass(slots=True, frozen=True)
class Leg:
    chain: ChainRecord
    trades: list[TradeRecord]
    profit: Decimal


@dataclass(slots=True, frozen=True)
class Entry:
    id: UUID  # the id of the chain that started it
    started_at: datetime
    ended_at: datetime | None
    outcome: HistoryOutcome
    profit: Decimal
    legs: list[Leg]


def group_chains(heads: Sequence[ChainHead]) -> list[list[ChainHead]]:
    """The rows made of signals' chains. `heads` oldest first; the rows come back newest start
    first. (A session's pairs are grouped by the database, on their run and pair number.)

    A Telegram opposite pair is not marked in the database, so it is recognised by the rule that
    allowed it (D-70): in a flip group, the opposite direction on the same asset, started while the
    first one was still running."""
    entries: list[list[ChainHead]] = []
    flips: dict[tuple[int, str], list[tuple[ChainHead, list[ChainHead]]]] = {}
    for head in heads:
        if head.strategy not in FLIP_STRATEGIES:
            entries.append([head])
            continue
        place = (head.group_id, head.asset)
        running = [
            (other, entry)
            for other, entry in flips.get(place, [])
            if _running_at(other, head.created_at)
        ]
        joined = next(
            (e for other, e in running if other.origin_direction is not head.origin_direction),
            None,
        )
        if joined is None:
            joined = []
            entries.append(joined)
        joined.append(head)
        flips[place] = [*running, (head, joined)]
    return entries[::-1]


def _running_at(chain: ChainHead, moment: datetime) -> bool:
    """Was `chain`, which started no later than `moment`, still running then? One that started in
    that very instant was, even if it also ended in it."""
    if chain.created_at == moment or chain.status in ACTIVE_CHAIN_STATUSES:
        return True
    return chain.ended_at is not None and chain.ended_at > moment


def outcome_of(statuses: Sequence[ChainStatus], profit: Decimal, results: int) -> HistoryOutcome:
    """`results` is how many of the entry's trades have one (won, lost or draw)."""
    if any(status in ACTIVE_CHAIN_STATUSES for status in statuses):
        return HistoryOutcome.RUNNING
    if ChainStatus.UNKNOWN in statuses:
        return HistoryOutcome.UNKNOWN
    if results == 0:
        return HistoryOutcome.NOT_PLACED
    if profit > 0:
        return HistoryOutcome.PROFIT
    return HistoryOutcome.LOSS if profit < 0 else HistoryOutcome.EVEN


async def history_page(
    session: AsyncSession,
    owner: int,
    *,
    group_id: int | None = None,
    account_type: AccountType | None = None,
    broker: Broker | None = None,
    outcome: HistoryOutcome | None = None,
    limit: int,
    offset: int,
) -> tuple[list[Entry], int]:
    """One person's rows, newest start first, and how many match."""
    chains = ChainRepository(session, owner)
    trades = TradeRepository(session, owner)

    signals = group_chains(
        await chains.signal_heads(group_id=group_id, account_type=account_type, broker=broker)
    )
    if outcome is not None:
        money = await trades.money_by_chain(
            group_id=group_id, account_type=account_type, broker=broker
        )
        signals = [g for g in signals if _outcome_from_totals(g, money) is outcome]
    pairs, pair_count = await chains.session_pairs(
        group_id=group_id,
        account_type=account_type,
        broker=broker,
        outcome=outcome,
        limit=offset + limit,
    )

    # both lists are newest first: merge them and cut the page out
    rows: list[tuple[datetime, SessionPair | list[ChainHead]]] = [
        *((pair.started_at, pair) for pair in pairs),
        *((group[0].created_at, group) for group in signals),
    ]
    rows.sort(key=lambda row: row[0], reverse=True)
    shown = [row for _, row in rows[offset : offset + limit]]

    records = await chains.get_many(
        [head.id for row in shown if isinstance(row, list) for head in row]
    )
    of_pair: dict[tuple[UUID | None, int | None], list[ChainRecord]] = {}
    for chain in await chains.of_pairs([row for row in shown if isinstance(row, SessionPair)]):
        of_pair.setdefault((chain.session_run_id, chain.pair_no), []).append(chain)
    members = [
        [records[head.id] for head in row]
        if isinstance(row, list)
        else of_pair[(row.run_id, row.pair_no)]
        for row in shown
    ]
    found = await trades.list_for_chains([chain.id for group in members for chain in group])
    return [_entry(group, found) for group in members], pair_count + len(signals)


def _outcome_from_totals(
    group: list[ChainHead], money: dict[UUID, tuple[Decimal, int]]
) -> HistoryOutcome:
    totals = [money.get(head.id, (ZERO, 0)) for head in group]
    return outcome_of(
        [head.status for head in group],
        sum((profit for profit, _ in totals), ZERO),
        sum(results for _, results in totals),
    )


def _entry(group: list[ChainRecord], found: dict[UUID, list[TradeRecord]]) -> Entry:
    """`group` oldest first."""
    first = group[0]
    # A session's pair is opened at one moment: the CALL side first. Other chains are shown in the
    # order they started, the CALL first when two were stored at the same moment.
    session = first.session_run_id is not None
    legs = []
    for chain in sorted(
        group,
        key=lambda c: (
            first.created_at if session else c.created_at,
            c.origin_direction is not Direction.CALL,
        ),
    ):
        trades = found.get(chain.id, [])
        profit = sum((t.profit for t in trades if t.profit is not None), ZERO)
        legs.append(Leg(chain=chain, trades=trades, profit=profit))
    ends = [leg.chain.ended_at for leg in legs]
    total = sum((leg.profit for leg in legs), ZERO)
    return Entry(
        id=first.id,
        started_at=first.created_at,
        ended_at=None if None in ends else max(e for e in ends if e is not None),
        outcome=outcome_of(
            [leg.chain.status for leg in legs],
            total,
            sum(t.profit is not None for leg in legs for t in leg.trades),
        ),
        profit=total,
        legs=legs,
    )
