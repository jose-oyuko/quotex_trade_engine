"""Column types that keep the schema portable and the stored data unambiguous."""

from __future__ import annotations

from dataclasses import asdict
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import JSON, BigInteger, DateTime, Dialect
from sqlalchemy.types import TypeDecorator

from app.domain.enums import OpenRule, Strategy
from app.domain.records import SimulationSpec
from app.market.detector import BreakBy, MarketRules, Pattern


class UTCDateTime(TypeDecorator[datetime]):
    """Timezone-aware UTC datetimes. SQLite drops the zone, so we always store UTC and re-attach
    it on the way out; naive datetimes are refused rather than guessed."""

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("naive datetime refused: use a timezone-aware datetime")
        return value.astimezone(UTC)

    def process_result_value(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        if value is None:
            return None
        return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


class Money(TypeDecorator[Decimal]):
    """Money as integer minor units (cents) in the database, `Decimal` in Python (decision D-22).
    Floats are refused, and so is anything with more than two decimals: rounding a stake is the
    strategy's job and must never happen silently at the storage layer."""

    impl = BigInteger
    cache_ok = True

    def process_bind_param(self, value: Decimal | None, dialect: Dialect) -> int | None:
        if value is None:
            return None
        if not isinstance(value, Decimal):
            raise TypeError(f"Money needs a Decimal, got {type(value).__name__}")
        minor = value.scaleb(2)
        if minor != minor.to_integral_value():
            raise ValueError(f"{value} has more than 2 decimal places")
        return int(minor)

    def process_result_value(self, value: int | None, dialect: Dialect) -> Decimal | None:
        if value is None:
            return None
        return Decimal(value).scaleb(-2)


class IntList(TypeDecorator[tuple[int, ...]]):
    """A tuple of integers stored as a JSON list (the weekdays of a trading session)."""

    impl = JSON
    cache_ok = True

    def process_bind_param(self, value: tuple[int, ...] | None, dialect: Dialect) -> Any:
        return None if value is None else [int(n) for n in value]

    def process_result_value(self, value: Any, dialect: Dialect) -> tuple[int, ...] | None:
        return None if value is None else tuple(int(n) for n in value)


class DecimalList(TypeDecorator[tuple[Decimal, ...]]):
    """A tuple of Decimals stored as a JSON list of strings (exact, no float round-trip)."""

    impl = JSON
    cache_ok = True

    def process_bind_param(self, value: tuple[Decimal, ...] | None, dialect: Dialect) -> Any:
        return None if value is None else [str(d) for d in value]

    def process_result_value(self, value: Any, dialect: Dialect) -> tuple[Decimal, ...] | None:
        return None if value is None else tuple(Decimal(s) for s in value)


class FlagList(TypeDecorator[tuple[bool, ...]]):
    """A tuple of yes/no flags stored as a JSON list (a custom strategy's steps, D-93)."""

    impl = JSON
    cache_ok = True

    def process_bind_param(self, value: tuple[bool, ...] | None, dialect: Dialect) -> Any:
        return None if value is None else [bool(flag) for flag in value]

    def process_result_value(self, value: Any, dialect: Dialect) -> tuple[bool, ...] | None:
        return None if value is None else tuple(bool(flag) for flag in value)


class MarketRulesJSON(TypeDecorator[MarketRules]):
    """What a session counts as a consolidation and a breakout, stored as a JSON object. A setting
    that is not there keeps its default (an empty object: all of them)."""

    impl = JSON
    cache_ok = True

    def process_bind_param(
        self, value: MarketRules | None, dialect: Dialect
    ) -> dict[str, Any] | None:
        return None if value is None else asdict(value)

    def process_result_value(
        self, value: dict[str, Any] | None, dialect: Dialect
    ) -> MarketRules | None:
        if value is None:
            return None
        known = dict(value)
        if "pattern" in known:
            known["pattern"] = Pattern(known["pattern"])
        if "breakout_by" in known:
            known["breakout_by"] = BreakBy(known["breakout_by"])
        return MarketRules(**known)


class SimulationSpecs(TypeDecorator[tuple[SimulationSpec, ...]]):
    """The simulations of a session, as a JSON list (stakes as strings: exact)."""

    impl = JSON
    cache_ok = True

    def process_bind_param(
        self, value: tuple[SimulationSpec, ...] | None, dialect: Dialect
    ) -> list[dict[str, Any]] | None:
        if value is None:
            return None
        return [
            {
                "strategy": s.strategy.value,
                "base_stake": str(s.base_stake),
                "max_steps": s.max_steps,
                "multipliers": [str(m) for m in s.multipliers],
                "opens": s.opens.value,
                "custom_pattern": None if s.custom_pattern is None else list(s.custom_pattern),
            }
            for s in value
        ]

    def process_result_value(
        self, value: list[dict[str, Any]] | None, dialect: Dialect
    ) -> tuple[SimulationSpec, ...] | None:
        if value is None:
            return None
        return tuple(
            SimulationSpec(
                strategy=Strategy(s["strategy"]),
                base_stake=Decimal(s["base_stake"]),
                max_steps=s["max_steps"],
                multipliers=tuple(Decimal(m) for m in s["multipliers"]),
                opens=OpenRule(s["opens"]),
                custom_pattern=None
                if s.get("custom_pattern") is None
                else tuple(bool(f) for f in s["custom_pattern"]),
            )
            for s in value
        )
