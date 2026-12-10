"""Trading sessions: what the owner sends to set one up, and what comes back (decision D-71)."""

from __future__ import annotations

from datetime import datetime, time
from decimal import Decimal
from typing import Annotated, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.api.schemas.groups import MAX_BASE_STAKE, MAX_STEPS, Multiplier
from app.api.schemas.market import Direction, MarketRulesIn
from app.domain.enums import (
    AccountType,
    Broker,
    HistoryOutcome,
    OpenRule,
    RepeatKind,
    RunEndReason,
    RunState,
    SessionMode,
    SimulationLegEnd,
    Strategy,
)
from app.domain.enums import Direction as TradeDirection
from app.engine.strategies import check_pattern, max_steps_of
from app.market.detector import MarketRules
from app.market.watch import MarketPhase

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Money = Annotated[Decimal, Field(gt=0, le=MAX_BASE_STAKE, max_digits=12, decimal_places=2)]


class _StrategyFields(BaseModel):
    """A strategy as a session or a simulation names it."""

    model_config = ConfigDict(extra="forbid")

    strategy: Strategy
    base_stake: Decimal = Field(gt=0, le=MAX_BASE_STAKE, max_digits=12, decimal_places=2)
    max_steps: int = Field(ge=0, le=MAX_STEPS)
    multipliers: list[Multiplier] = Field(default_factory=list, max_length=MAX_STEPS)
    custom_pattern: list[bool] | None = Field(
        default=None,
        max_length=MAX_STEPS + 1,
        description="`custom` only: one entry per trade; true means the opposite of the first "
        "trade. The first entry is always false.",
    )

    @model_validator(mode="after")
    def _one_multiplier_per_step(self) -> Self:
        if len(self.multipliers) != self.max_steps:
            raise ValueError(
                "need exactly one multiplier per step: "
                f"max_steps={self.max_steps}, got {len(self.multipliers)}"
            )
        limit = max_steps_of(self.strategy)
        if limit is not None and self.max_steps > limit:
            raise ValueError(
                f"growing flip has at most {limit} steps (9 trades in all), got {self.max_steps}"
            )
        try:
            check_pattern(
                self.strategy,
                self.max_steps,
                None if self.custom_pattern is None else tuple(self.custom_pattern),
            )
        except ValueError as exc:
            raise ValueError(str(exc)) from exc
        return self


class SessionStrategyIn(_StrategyFields):
    """The strategy part of a session: the same rules as a group's (docs/DOMAIN.md section 5). The
    CALL and the PUT of every pair are two chains that each follow it."""

    min_payout_pct: int = Field(
        default=0,
        ge=0,
        le=100,
        description="A round is skipped, and nothing is sent, if the asset pays less than this.",
    )


class SimulationIn(_StrategyFields):
    """Another way of trading the same market, simulated beside the session (no orders are sent).
    Its targets, window, trade length and minimum payout are the session's."""

    opens: OpenRule = Field(
        default=OpenRule.WINDOW,
        description="`window` or `breakout`, as on the session; `breakout` uses the session's "
        "`market` and `trend_max_candles`.",
    )


class SessionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Name
    enabled: bool = True
    broker: Broker = Field(
        default=Broker.QUOTEX,
        description="Where its trades are placed: `quotex` or `deriv` (decision D-75).",
    )
    asset: str = Field(
        min_length=3,
        max_length=20,
        description="Quotex: `EURUSD` or `EURUSD_otc`. Deriv: a forex pair (`EURUSD`, 15 minutes "
        "or more) or a synthetic index (`R_75`, `1HZ100V`, 1 minute or more).",
    )
    duration_s: int = Field(
        description="The trade length in seconds, also the candle length: 60, 120, 180, 300, 600, "
        "900, 1800, 3600 or 14400."
    )
    start_time: time = Field(description="Wall-clock time in `timezone`, `HH:MM`.")
    end_time: time = Field(
        description="Wall-clock time in `timezone`. Before `start_time` means the window crosses "
        "midnight."
    )
    timezone: str = Field(
        min_length=1, max_length=64, description="`UTC-3`, `UTC+5:30` or an IANA zone name."
    )
    repeat: RepeatKind = Field(
        description="`once`: the next window only, never again. `weekdays`: on the chosen days."
    )
    weekdays: list[int] = Field(
        default_factory=list,
        max_length=7,
        description="0 = Monday ... 6 = Sunday. Needed when `repeat` is `weekdays`.",
    )
    pause_s: int = Field(
        default=0,
        ge=0,
        le=86_400,
        description="Seconds to wait after both chains of a pair have ended, before the next pair.",
    )
    profit_target: Money | None = Field(
        default=None, description="The session stops opening pairs when its profit reaches this."
    )
    loss_limit: Money | None = Field(
        default=None,
        description="The session stops opening pairs when its loss reaches this. Chains already "
        "running finish, so this does not cap the total loss.",
    )
    max_pairs: int | None = Field(default=None, ge=1, le=100_000)
    mode: SessionMode = Field(
        default=SessionMode.SEQUENTIAL,
        description="`sequential`: one pair at a time, the next after both chains ended (and "
        "`pause_s`). `every_candle`: a pair at every candle, up to `max_open_pairs` open at once.",
    )
    max_open_pairs: int = Field(
        default=1,
        ge=1,
        le=50,
        description="`every_candle` only: at most this many pairs open at once (a pair is open "
        "while one of its chains runs); a candle that finds the limit reached is skipped.",
    )
    strategy: SessionStrategyIn
    opens: OpenRule = Field(
        default=OpenRule.WINDOW,
        description="`window`: pairs all through the window. `breakout`: only while a trend is on, "
        "after a breakout out of a consolidation, seen live on candles of the trade length "
        "(a real session: Deriv only; trade lengths up to 15 minutes).",
    )
    market: MarketRulesIn = Field(
        default_factory=MarketRulesIn,
        description="`breakout`: what counts as a consolidation and a breakout.",
    )
    trend_max_candles: int | None = Field(
        default=20,
        ge=1,
        le=1000,
        description="`breakout`: a trend older than this many candles opens no more pairs (null: "
        "until the next consolidation).",
    )

    simulations: list[SimulationIn] = Field(
        default_factory=list,
        max_length=5,
        description="Other ways of trading to simulate beside every run, on the live prices "
        "(Deriv and Quotex; a simulation that opens after a breakout on Quotex starts from the "
        "live prices alone, so it needs time to warm up).",
    )

    @model_validator(mode="after")
    def _rules_make_sense(self) -> Self:
        MarketRules(**self.market.model_dump())  # raises ValueError, in words
        return self

    @model_validator(mode="after")
    def _weekdays_are_days(self) -> Self:
        if any(not 0 <= d <= 6 for d in self.weekdays):
            raise ValueError("weekdays are numbers from 0 (Monday) to 6 (Sunday)")
        if self.repeat is RepeatKind.WEEKDAYS and not self.weekdays:
            raise ValueError("choose at least one day of the week")
        return self


class SessionStrategyOut(BaseModel):
    strategy: Strategy
    base_stake: Decimal
    max_steps: int
    multipliers: list[Decimal]
    min_payout_pct: int
    custom_pattern: list[bool] | None = None


class SimulationOut(BaseModel):
    """What one simulated way of trading did beside a run. No order was sent."""

    id: UUID
    number: int
    strategy: Strategy
    base_stake: Decimal
    max_steps: int
    multipliers: list[Decimal]
    opens: OpenRule
    custom_pattern: list[bool] | None = None
    state: RunState
    pairs_opened: int
    rounds_skipped: int
    trades: int
    trades_won: int
    chains_won: int
    chains_lost: int = Field(description="Chains that lost every step.")
    chains_cut: int = Field(description="Chains that ended because a price could not be read.")
    profit: Decimal
    end_reason: RunEndReason | None
    note: str | None
    checked: int = Field(description="Real trades of the run the same price rule was applied to.")
    agreed: int = Field(description="Of those, the ones where it gave the broker's answer.")


class SimulationTradeOut(BaseModel):
    id: UUID
    pair_no: int
    origin: TradeDirection
    step: int
    direction: TradeDirection
    stake: Decimal
    started_at: datetime
    entry: float
    exit: float
    profit: Decimal
    real_timing: bool = Field(description="Started at the second a real trade of the run did.")


class SimulationLegOut(BaseModel):
    """One side of a simulated pair: the trades it took, and how it ended."""

    origin: TradeDirection = Field(description="The direction the side started in.")
    trades: list[SimulationTradeOut] = Field(description="In step order.")
    profit: Decimal
    end: SimulationLegEnd = Field(
        description="`won`; `exhausted` (lost its last step); `running` (lost a step, the next is "
        "still to come); `cut` (lost a step and no more came: a price was missing, or the "
        "simulation was stopped)."
    )


class SimulationEntryOut(BaseModel):
    """One row of a simulation's history: a pair it opened and everything that followed."""

    pair_no: int
    started_at: datetime
    outcome: HistoryOutcome
    profit: Decimal
    legs: list[SimulationLegOut] = Field(description="The CALL side first.")


class SessionRunOut(BaseModel):
    id: UUID
    session_id: int
    started_by: str = Field(description="`schedule` or `manual`.")
    account_type: AccountType
    started_at: datetime
    window_end: datetime
    state: RunState
    updated_at: datetime
    pairs_opened: int
    rounds_skipped: int
    lopsided_pairs: int = Field(description="Pairs where only one leg was ever running.")
    profit: Decimal
    ended_at: datetime | None
    end_reason: RunEndReason | None
    note: str | None
    simulations: list[SimulationOut] = Field(
        description="What was simulated beside the run (filled in the list of runs).",
    )


class SimulatingOut(BaseModel):
    """The simulations of a session that are still going."""

    run: SessionRunOut = Field(
        description="The real run they are beside. `ended` when it stopped early on its own "
        "target or number of pairs: they go on by their own rules. While it is still going, "
        "`active_run` has its current figures."
    )
    items: list[SimulationOut]


class MarketNowOut(BaseModel):
    """What the market of a running trend session is doing."""

    phase: MarketPhase
    may_open: bool = Field(description="Whether a pair may open now.")
    text: str = Field(description="The same, in words.")
    high: float | None = Field(description="`consolidating`: the top of its range.")
    low: float | None
    direction: Direction | None = Field(description="`trending`: the way it broke out.")
    since: datetime | None = Field(description="`trending`: when the breakout was known.")
    until: datetime | None = Field(
        description="`trending`: when it gets too old to open pairs (null: no limit)."
    )


class SessionOut(BaseModel):
    id: int
    name: str
    enabled: bool
    group_id: int = Field(description="The session's hidden group: its chains and trades carry it.")
    broker: Broker
    asset: str
    duration_s: int
    start_time: time
    end_time: time
    timezone: str
    repeat: RepeatKind
    weekdays: list[int]
    pause_s: int
    profit_target: Decimal | None
    loss_limit: Decimal | None
    max_pairs: int | None
    mode: SessionMode
    max_open_pairs: int
    strategy: SessionStrategyOut | None
    opens: OpenRule
    market: MarketRulesIn
    trend_max_candles: int | None
    simulations: list[SimulationIn] = Field(description="What is simulated beside each run.")
    simulating: SimulatingOut | None = Field(
        description="The simulations still going (null when there are none)."
    )
    market_now: MarketNowOut | None = Field(
        description="The running trend session's view of the market (null otherwise)."
    )
    next_window_start: datetime | None = Field(
        description="When it will start by itself next (null: switched off, or a finished 'once')."
    )
    next_window_end: datetime | None
    warnings: list[str]
    active_run: SessionRunOut | None
    created_at: datetime
    updated_at: datetime
