"""The trade history grouped the way it is read: one row per opening and its recoveries."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.deps import CurrentUserDep, SessionDep
from app.api.schemas.common import DEFAULT_PAGE_SIZE, LimitParam, OffsetParam, Page
from app.api.schemas.records import HistoryEntryOut, HistoryLegOut, chain_out, trade_out
from app.domain.enums import AccountType, Broker, HistoryOutcome
from app.services.history import Entry, history_page

router = APIRouter(prefix="/history", tags=["history"])


def _entry_out(entry: Entry) -> HistoryEntryOut:
    return HistoryEntryOut(
        id=entry.id,
        started_at=entry.started_at,
        ended_at=entry.ended_at,
        outcome=entry.outcome,
        profit=entry.profit,
        legs=[
            HistoryLegOut(
                chain=chain_out(leg.chain),
                trades=[trade_out(t) for t in leg.trades],
                profit=leg.profit,
            )
            for leg in entry.legs
        ],
    )


@router.get("", response_model=Page[HistoryEntryOut])
async def list_history(
    session: SessionDep,
    user: CurrentUserDep,
    group_id: int | None = None,
    account_type: AccountType | None = None,
    broker: Broker | None = None,
    outcome: HistoryOutcome | None = None,
    limit: LimitParam = DEFAULT_PAGE_SIZE,
    offset: OffsetParam = 0,
) -> Page[HistoryEntryOut]:
    """Newest start first. A row holds one chain, or the chains opened to run together (a
    session's pair, a flip group's opposite pair)."""
    entries, total = await history_page(
        session,
        user.id,
        group_id=group_id,
        account_type=account_type,
        broker=broker,
        outcome=outcome,
        limit=limit,
        offset=offset,
    )
    return Page(items=[_entry_out(e) for e in entries], total=total, limit=limit, offset=offset)
