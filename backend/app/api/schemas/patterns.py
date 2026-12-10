"""Saved custom patterns (decision D-93): a name and one direction per trade."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


class PatternIn(BaseModel):
    """`pattern[i]` is true when trade i goes the opposite way to the first trade."""

    model_config = ConfigDict(extra="forbid")

    name: Name
    pattern: list[bool] = Field(
        min_length=2,
        max_length=21,
        description="One entry per trade; the first is always false (the signal's own direction).",
    )

    @model_validator(mode="after")
    def _first_is_the_own_direction(self) -> Self:
        if self.pattern[0]:
            raise ValueError("the first trade is the signal's own direction")
        return self


class PatternOut(BaseModel):
    id: int
    name: str
    pattern: list[bool]
    created_at: datetime
    updated_at: datetime
