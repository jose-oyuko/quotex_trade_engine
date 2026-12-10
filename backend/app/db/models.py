"""SQLAlchemy table definitions.

Portable on purpose (decision D-3): plain types, enums stored as short strings, no SQLite-only
constructs. The only dialect-minded detail is the integer primary key of `groups`, a plain
`Integer` so that SQLite auto-increments it (PostgreSQL does too).
"""

from __future__ import annotations

from datetime import datetime, time
from decimal import Decimal
from enum import StrEnum
from uuid import UUID

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    CheckConstraint,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    Time,
    UniqueConstraint,
    Uuid,
    false,
    true,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.types import (
    DecimalList,
    FlagList,
    IntList,
    MarketRulesJSON,
    Money,
    SimulationSpecs,
    UTCDateTime,
)
from app.domain.enums import (
    AccountType,
    AssetSuffixMode,
    Broker,
    ChainStatus,
    Direction,
    GroupSource,
    LinkKind,
    OpenRule,
    RepeatKind,
    RunEndReason,
    RunState,
    SessionMode,
    SignalStatus,
    Strategy,
    TradeStatus,
    UserRole,
)
from app.domain.records import SimulationSpec
from app.market.detector import MarketRules


def _enum[E: StrEnum](enum_class: type[E]) -> Enum:
    """Store the enum's value in a VARCHAR; no database-native enum, no CHECK on the values."""
    return Enum(
        enum_class,
        native_enum=False,
        create_constraint=False,
        length=24,
        values_callable=lambda members: [m.value for m in members],
    )


def _owner() -> Mapped[int]:
    """The person a row belongs to (decision D-87). Every query on these tables filters by it."""
    return mapped_column(ForeignKey("users.id"), index=True)


class Group(Base):
    __tablename__ = "groups"
    # Two people may follow the same chat; one person may not follow it twice.
    __table_args__ = (UniqueConstraint("user_id", "telegram_chat_id", name="uq_groups_user_chat"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = _owner()
    # None for the hidden group of a trading session (many NULLs are allowed by the unique index)
    telegram_chat_id: Mapped[int | None] = mapped_column(BigInteger)
    title: Mapped[str] = mapped_column(String(255))
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime)
    source: Mapped[GroupSource] = mapped_column(
        _enum(GroupSource), default=GroupSource.TELEGRAM, server_default=GroupSource.TELEGRAM.value
    )
    broker: Mapped[Broker] = mapped_column(
        _enum(Broker), default=Broker.QUOTEX, server_default=Broker.QUOTEX.value
    )


class GroupSettings(Base):
    __tablename__ = "group_settings"
    __table_args__ = (
        CheckConstraint("base_stake > 0", name="base_stake_positive"),
        CheckConstraint("max_steps >= 0", name="max_steps_not_negative"),
        CheckConstraint("min_payout_pct BETWEEN 0 AND 100", name="min_payout_range"),
    )

    group_id: Mapped[int] = mapped_column(
        ForeignKey("groups.id", ondelete="CASCADE"), primary_key=True
    )
    parser: Mapped[str] = mapped_column(String(64))
    asset_suffix_mode: Mapped[AssetSuffixMode] = mapped_column(_enum(AssetSuffixMode))
    timezone: Mapped[str] = mapped_column(String(64))
    strategy: Mapped[Strategy] = mapped_column(_enum(Strategy))
    base_stake: Mapped[Decimal] = mapped_column(Money)
    max_steps: Mapped[int] = mapped_column(SmallInteger)
    multipliers: Mapped[tuple[Decimal, ...]] = mapped_column(DecimalList)
    min_payout_pct: Mapped[int] = mapped_column(SmallInteger)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime)
    allow_opposite_pair: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=false()
    )
    # Strategy.CUSTOM only: one flag per trade (decision D-93); null for every other strategy.
    custom_pattern: Mapped[tuple[bool, ...] | None] = mapped_column(FlagList)


class Signal(Base):
    """The signal inbox: one row per received message, parsed or not."""

    __tablename__ = "signals"
    __table_args__ = (
        Index("ix_signals_group_id_received_at", "group_id", "received_at"),
        Index("ix_signals_group_id_telegram_message_id", "group_id", "telegram_message_id"),
        Index("ix_signals_user_id_status_received_at", "user_id", "status", "received_at"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    user_id: Mapped[int] = _owner()
    group_id: Mapped[int] = mapped_column(ForeignKey("groups.id"))
    telegram_message_id: Mapped[int | None] = mapped_column(BigInteger)
    received_at: Mapped[datetime] = mapped_column(UTCDateTime)
    raw_text: Mapped[str] = mapped_column(Text)
    status: Mapped[SignalStatus] = mapped_column(_enum(SignalStatus))
    reason: Mapped[str | None] = mapped_column(String(255))
    asset: Mapped[str | None] = mapped_column(String(32))
    direction: Mapped[Direction | None] = mapped_column(_enum(Direction))
    duration_s: Mapped[int | None] = mapped_column(Integer)
    entry_time: Mapped[datetime | None] = mapped_column(UTCDateTime)


class Chain(Base):
    __tablename__ = "chains"
    __table_args__ = (
        Index("ix_chains_user_id_status", "user_id", "status"),
        Index("ix_chains_group_id_asset_status", "group_id", "asset", "status"),
        Index("ix_chains_user_id_account_type_created_at", "user_id", "account_type", "created_at"),
        Index(
            "ix_chains_user_id_broker_account_type_created_at",
            "user_id",
            "broker",
            "account_type",
            "created_at",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    user_id: Mapped[int] = _owner()
    group_id: Mapped[int] = mapped_column(ForeignKey("groups.id"))
    signal_id: Mapped[UUID | None] = mapped_column(ForeignKey("signals.id"))
    asset: Mapped[str] = mapped_column(String(32))
    origin_direction: Mapped[Direction] = mapped_column(_enum(Direction))
    duration_s: Mapped[int] = mapped_column(Integer)
    account_type: Mapped[AccountType] = mapped_column(_enum(AccountType))
    strategy: Mapped[Strategy] = mapped_column(_enum(Strategy))
    status: Mapped[ChainStatus] = mapped_column(_enum(ChainStatus))
    step: Mapped[int] = mapped_column(SmallInteger)
    consecutive_losses: Mapped[int] = mapped_column(SmallInteger)
    max_steps: Mapped[int] = mapped_column(SmallInteger)
    base_stake: Mapped[Decimal] = mapped_column(Money)
    multipliers: Mapped[tuple[Decimal, ...]] = mapped_column(DecimalList)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime)
    ended_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    end_reason: Mapped[str | None] = mapped_column(String(255))
    session_run_id: Mapped[UUID | None] = mapped_column(ForeignKey("session_runs.id"))
    pair_no: Mapped[int | None] = mapped_column(SmallInteger)
    broker: Mapped[Broker] = mapped_column(
        _enum(Broker), default=Broker.QUOTEX, server_default=Broker.QUOTEX.value
    )
    custom_pattern: Mapped[tuple[bool, ...] | None] = mapped_column(FlagList)


class Trade(Base):
    __tablename__ = "trades"
    __table_args__ = (
        Index("ix_trades_chain_id_step", "chain_id", "step"),
        Index("ix_trades_user_id_status", "user_id", "status"),
        Index("ix_trades_user_id_account_type_settled_at", "user_id", "account_type", "settled_at"),
        Index(
            "ix_trades_group_id_account_type_settled_at", "group_id", "account_type", "settled_at"
        ),
        Index("ix_trades_user_id_account_type_asset", "user_id", "account_type", "asset"),
        Index(
            "ix_trades_user_id_broker_account_type_settled_at",
            "user_id",
            "broker",
            "account_type",
            "settled_at",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    user_id: Mapped[int] = _owner()
    chain_id: Mapped[UUID] = mapped_column(ForeignKey("chains.id"))
    group_id: Mapped[int] = mapped_column(ForeignKey("groups.id"))
    step: Mapped[int] = mapped_column(SmallInteger)
    asset: Mapped[str] = mapped_column(String(32))
    direction: Mapped[Direction] = mapped_column(_enum(Direction))
    duration_s: Mapped[int] = mapped_column(Integer)
    stake: Mapped[Decimal] = mapped_column(Money)
    account_type: Mapped[AccountType] = mapped_column(_enum(AccountType))
    status: Mapped[TradeStatus] = mapped_column(_enum(TradeStatus))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    payout_pct: Mapped[int | None] = mapped_column(SmallInteger)
    profit: Mapped[Decimal | None] = mapped_column(Money)
    broker_order_id: Mapped[str | None] = mapped_column(String(64))
    opened_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    expires_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    settled_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    error: Mapped[str | None] = mapped_column(String(500))
    # Latency checkpoints: monotonic nanoseconds (see TradeRecord).
    t_msg_received_ns: Mapped[int | None] = mapped_column(BigInteger)
    t_parsed_ns: Mapped[int | None] = mapped_column(BigInteger)
    t_decided_ns: Mapped[int | None] = mapped_column(BigInteger)
    t_order_sent_ns: Mapped[int | None] = mapped_column(BigInteger)
    t_order_acked_ns: Mapped[int | None] = mapped_column(BigInteger)
    broker: Mapped[Broker] = mapped_column(
        _enum(Broker), default=Broker.QUOTEX, server_default=Broker.QUOTEX.value
    )


class RiskEvent(Base):
    __tablename__ = "risk_events"
    __table_args__ = (Index("ix_risk_events_user_id_occurred_at", "user_id", "occurred_at"),)

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    user_id: Mapped[int] = _owner()
    occurred_at: Mapped[datetime] = mapped_column(UTCDateTime)
    kind: Mapped[str] = mapped_column(String(64))
    group_id: Mapped[int | None] = mapped_column(ForeignKey("groups.id"))
    message: Mapped[str] = mapped_column(String(500))
    details: Mapped[dict[str, object] | None] = mapped_column(JSON)


class BalanceSnapshot(Base):
    __tablename__ = "balance_snapshots"
    __table_args__ = (
        Index(
            "ix_balance_snapshots_user_id_account_type_taken_at",
            "user_id",
            "account_type",
            "taken_at",
        ),
        Index(
            "ix_balance_snapshots_user_id_broker_account_type_taken_at",
            "user_id",
            "broker",
            "account_type",
            "taken_at",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    user_id: Mapped[int] = _owner()
    taken_at: Mapped[datetime] = mapped_column(UTCDateTime)
    account_type: Mapped[AccountType] = mapped_column(_enum(AccountType))
    balance: Mapped[Decimal] = mapped_column(Money)
    broker: Mapped[Broker] = mapped_column(
        _enum(Broker), default=Broker.QUOTEX, server_default=Broker.QUOTEX.value
    )


class TradingSession(Base):
    """A saved trading session (decision D-71). Its strategy settings are the `group_settings` row
    of its hidden group."""

    __tablename__ = "trading_sessions"
    __table_args__ = (
        CheckConstraint("duration_s > 0", name="duration_positive"),
        CheckConstraint("pause_s >= 0", name="pause_not_negative"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = _owner()
    name: Mapped[str] = mapped_column(String(80))
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    group_id: Mapped[int] = mapped_column(ForeignKey("groups.id"), unique=True)
    asset: Mapped[str] = mapped_column(String(32))
    duration_s: Mapped[int] = mapped_column(Integer)
    start_time: Mapped[time] = mapped_column(Time)
    end_time: Mapped[time] = mapped_column(Time)
    timezone: Mapped[str] = mapped_column(String(64))
    repeat: Mapped[RepeatKind] = mapped_column(_enum(RepeatKind))
    weekdays: Mapped[tuple[int, ...]] = mapped_column(IntList)
    pause_s: Mapped[int] = mapped_column(Integer)
    profit_target: Mapped[Decimal | None] = mapped_column(Money)
    loss_limit: Mapped[Decimal | None] = mapped_column(Money)
    max_pairs: Mapped[int | None] = mapped_column(Integer)
    mode: Mapped[SessionMode] = mapped_column(
        _enum(SessionMode),
        default=SessionMode.SEQUENTIAL,
        server_default=SessionMode.SEQUENTIAL.value,
    )
    max_open_pairs: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    broker: Mapped[Broker] = mapped_column(
        _enum(Broker), default=Broker.QUOTEX, server_default=Broker.QUOTEX.value
    )
    opens: Mapped[OpenRule] = mapped_column(
        _enum(OpenRule), default=OpenRule.WINDOW, server_default=OpenRule.WINDOW.value
    )
    market: Mapped[MarketRules] = mapped_column(
        MarketRulesJSON, default=MarketRules, server_default="{}"
    )
    # no server default: None means "no limit" and must be stored as that
    trend_max_candles: Mapped[int | None] = mapped_column(Integer)
    simulations: Mapped[tuple[SimulationSpec, ...]] = mapped_column(
        SimulationSpecs, default=tuple, server_default="[]"
    )
    once_after: Mapped[datetime] = mapped_column(UTCDateTime)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime)


class SessionRun(Base):
    """One occurrence of a trading session: what it did and why it ended."""

    __tablename__ = "session_runs"
    __table_args__ = (
        Index("ix_session_runs_session_id_started_at", "session_id", "started_at"),
        Index("ix_session_runs_user_id_state", "user_id", "state"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    user_id: Mapped[int] = _owner()
    session_id: Mapped[int] = mapped_column(ForeignKey("trading_sessions.id"))
    started_by: Mapped[str] = mapped_column(String(16))
    account_type: Mapped[AccountType] = mapped_column(_enum(AccountType))
    started_at: Mapped[datetime] = mapped_column(UTCDateTime)
    window_end: Mapped[datetime] = mapped_column(UTCDateTime)
    state: Mapped[RunState] = mapped_column(_enum(RunState))
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime)
    pairs_opened: Mapped[int] = mapped_column(Integer, default=0)
    rounds_skipped: Mapped[int] = mapped_column(Integer, default=0)
    lopsided_pairs: Mapped[int] = mapped_column(Integer, default=0)
    profit: Mapped[Decimal] = mapped_column(Money, default=Decimal(0))
    ended_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    end_reason: Mapped[RunEndReason | None] = mapped_column(_enum(RunEndReason))
    note: Mapped[str | None] = mapped_column(String(500))


class Simulation(Base):
    """What one simulated way of trading did beside one run (decision D-92). Nothing here is a
    trade: reports, limits and history never read these tables."""

    __tablename__ = "simulations"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    user_id: Mapped[int] = _owner()
    run_id: Mapped[UUID] = mapped_column(ForeignKey("session_runs.id"), index=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("trading_sessions.id"))
    number: Mapped[int] = mapped_column(Integer)
    strategy: Mapped[Strategy] = mapped_column(_enum(Strategy))
    base_stake: Mapped[Decimal] = mapped_column(Money)
    max_steps: Mapped[int] = mapped_column(Integer)
    multipliers: Mapped[tuple[Decimal, ...]] = mapped_column(DecimalList)
    custom_pattern: Mapped[tuple[bool, ...] | None] = mapped_column(FlagList)
    opens: Mapped[OpenRule] = mapped_column(_enum(OpenRule))
    state: Mapped[RunState] = mapped_column(_enum(RunState))
    started_at: Mapped[datetime] = mapped_column(UTCDateTime)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime)
    pairs_opened: Mapped[int] = mapped_column(Integer, default=0)
    rounds_skipped: Mapped[int] = mapped_column(Integer, default=0)
    trades: Mapped[int] = mapped_column(Integer, default=0)
    trades_won: Mapped[int] = mapped_column(Integer, default=0)
    chains_won: Mapped[int] = mapped_column(Integer, default=0)
    chains_lost: Mapped[int] = mapped_column(Integer, default=0)
    chains_cut: Mapped[int] = mapped_column(Integer, default=0)
    profit: Mapped[Decimal] = mapped_column(Money, default=Decimal(0))
    ended_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    end_reason: Mapped[RunEndReason | None] = mapped_column(_enum(RunEndReason))
    note: Mapped[str | None] = mapped_column(String(500))
    checked: Mapped[int] = mapped_column(Integer, default=0)
    agreed: Mapped[int] = mapped_column(Integer, default=0)


class SimulationTrade(Base):
    """One trade a simulation would have placed."""

    __tablename__ = "simulation_trades"
    __table_args__ = (
        Index("ix_simulation_trades_simulation_id_started_at", "simulation_id", "started_at"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    user_id: Mapped[int] = _owner()
    simulation_id: Mapped[UUID] = mapped_column(ForeignKey("simulations.id"))
    pair_no: Mapped[int] = mapped_column(Integer)
    origin: Mapped[Direction] = mapped_column(_enum(Direction))
    step: Mapped[int] = mapped_column(Integer)
    direction: Mapped[Direction] = mapped_column(_enum(Direction))
    stake: Mapped[Decimal] = mapped_column(Money)
    started_at: Mapped[datetime] = mapped_column(UTCDateTime)
    entry: Mapped[float] = mapped_column(Float)
    exit: Mapped[float] = mapped_column(Float)
    profit: Mapped[Decimal] = mapped_column(Money)
    real_timing: Mapped[bool] = mapped_column(Boolean)


class StrategyPattern(Base):
    """A named custom pattern the owner saved to reuse (decision D-93)."""

    __tablename__ = "strategy_patterns"
    __table_args__ = (UniqueConstraint("user_id", "name", name="uq_strategy_patterns_user_name"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = _owner()
    name: Mapped[str] = mapped_column(String(80))
    pattern: Mapped[tuple[bool, ...]] = mapped_column(FlagList)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime)


class AppSetting(Base):
    """A setting of the whole installation (log level, Quotex host): the admin's, not a person's."""

    __tablename__ = "app_settings"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[object] = mapped_column(JSON)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime)


class UserSetting(Base):
    """A setting of one person: the engine's on/off, REAL allowed, brokers off, risk limits, the
    kill switch, paused groups (decision D-87)."""

    __tablename__ = "user_settings"

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[object] = mapped_column(JSON)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime)


class User(Base):
    """A person who can log in: the admin, and later the people the admin invites (D-59, D-87)."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[UserRole] = mapped_column(_enum(UserRole))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime)
    password_changed_at: Mapped[datetime] = mapped_column(UTCDateTime)
    # A deactivated account cannot log in and has no session; its data stays (decision D-87).
    active: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    # Where the admin can reach this person (a Telegram @name, without the @); later an e-mail.
    telegram_username: Mapped[str | None] = mapped_column(String(64))
    last_seen_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    # The chat the Telegram bot writes to, known once the person pressed Start (Phase 37, D-88).
    # One chat belongs to one account, so a link can never be sent to somebody else's account.
    telegram_chat_id: Mapped[int | None] = mapped_column(BigInteger, unique=True)
    # Telegram refused a message: the person blocked the bot. Cleared when they write to it again.
    telegram_blocked_at: Mapped[datetime | None] = mapped_column(UTCDateTime)


class AccountLink(Base):
    """A one-time link: an invitation to make an account, or a new password for one (D-88). Only the
    SHA-256 of its secret is stored, like a login session's token (D-60)."""

    __tablename__ = "account_links"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    kind: Mapped[LinkKind] = mapped_column(_enum(LinkKind))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime)
    note: Mapped[str | None] = mapped_column(String(200))  # whom an invitation is for
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))  # whose, for a reset
    used_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    used_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))  # who the invitation made
    cancelled_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    # The address the link was made for (so the bot can send a sign-up link without a request).
    origin: Mapped[str | None] = mapped_column(String(255))
    # An invitation opened in the bot: the chat that pressed Start, to be given to the new account.
    telegram_chat_id: Mapped[int | None] = mapped_column(BigInteger)
    telegram_name: Mapped[str | None] = mapped_column(String(64))


class ResetRequest(Base):
    """ "Forgot password?": a person asked the admin for a reset link (D-88)."""

    __tablename__ = "reset_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    requested_at: Mapped[datetime] = mapped_column(UTCDateTime)
    resolved_at: Mapped[datetime | None] = mapped_column(UTCDateTime)


class AuthSession(Base):
    """A logged-in browser. Only the SHA-256 of the cookie's token is stored (decision D-60)."""

    __tablename__ = "auth_sessions"
    __table_args__ = (Index("ix_auth_sessions_user_id", "user_id"),)

    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    last_seen_at: Mapped[datetime] = mapped_column(UTCDateTime)
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime)


class StoredSecret(Base):
    """A secret typed into the dashboard, encrypted (decision D-61). Never holds a plain value.
    Each belongs to one person, and the encryption binds it to them (D-87)."""

    __tablename__ = "secrets"

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    name: Mapped[str] = mapped_column(String(64), primary_key=True)
    ciphertext: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime)
