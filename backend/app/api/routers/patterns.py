"""The owner's saved custom patterns (decision D-93)."""

from __future__ import annotations

from fastapi import APIRouter, Response

from app.api.deps import PatternsDep
from app.api.schemas.patterns import PatternIn, PatternOut
from app.domain.records import StrategyPatternRecord

router = APIRouter(prefix="/patterns", tags=["patterns"])


def _out(record: StrategyPatternRecord) -> PatternOut:
    return PatternOut(
        id=record.id or 0,
        name=record.name,
        pattern=list(record.pattern),
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


@router.get("", response_model=list[PatternOut])
async def list_patterns(patterns: PatternsDep) -> list[PatternOut]:
    return [_out(record) for record in await patterns.list_all()]


@router.post("", response_model=PatternOut, status_code=201)
async def create_pattern(body: PatternIn, response: Response, patterns: PatternsDep) -> PatternOut:
    record = await patterns.create(body.name, body.pattern)
    response.headers["Location"] = f"/api/v1/patterns/{record.id or 0}"
    return _out(record)


@router.put("/{pattern_id}", response_model=PatternOut)
async def update_pattern(pattern_id: int, body: PatternIn, patterns: PatternsDep) -> PatternOut:
    return _out(await patterns.update(pattern_id, body.name, body.pattern))


@router.delete("/{pattern_id}", status_code=204)
async def delete_pattern(pattern_id: int, patterns: PatternsDep) -> Response:
    await patterns.delete(pattern_id)
    return Response(status_code=204)
