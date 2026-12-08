"""Typed events. Each carries a snapshot of the record it describes, so a consumer (the DB writer,
the WebSocket hub) never has to ask anyone for more data."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import ClassVar, Literal

from app.domain.enums import AccountType
from app.domain.records import (
    AppSettingRecord,
    BalanceSnapshotRecord,
    ChainRecord,
    RiskEventRecord,
    SessionRunRecord,
    SignalRecord,
    SimulationRecord,
    SimulationTradeRecord,
    TradeRecord,
)


@dataclass(slots=True, frozen=True, kw_only=True)
class Event:
    """`user_id` is the person the event belongs to (decision D-87). It is stamped by the bus the
    publisher was given (`EventBus.scoped`), not by the publisher; None only for what belongs to
    everybody (a price download) or has not gone through a person's bus. The database writer
    refuses a stored kind of event without one, and a person's live feed passes only their own."""

    name: ClassVar[str]
    occurred_at: datetime
    user_id: int | None = None


@dataclass(slots=True, frozen=True, kw_only=True)
class SignalReceived(Event):
    name: ClassVar[str] = "signal.received"
    signal: SignalRecord


@dataclass(slots=True, frozen=True, kw_only=True)
class ChainStarted(Event):
    name: ClassVar[str] = "chain.started"
    chain: ChainRecord


@dataclass(slots=True, frozen=True, kw_only=True)
class ChainAdvanced(Event):
    name: ClassVar[str] = "chain.advanced"
    chain: ChainRecord


@dataclass(slots=True, frozen=True, kw_only=True)
class ChainEnded(Event):
    name: ClassVar[str] = "chain.ended"
    chain: ChainRecord


@dataclass(slots=True, frozen=True, kw_only=True)
class TradeOpened(Event):
    name: ClassVar[str] = "trade.opened"
    trade: TradeRecord


@dataclass(slots=True, frozen=True, kw_only=True)
class TradeSettled(Event):
    name: ClassVar[str] = "trade.settled"
    trade: TradeRecord


@dataclass(slots=True, frozen=True, kw_only=True)
class RiskTripped(Event):
    name: ClassVar[str] = "risk.tripped"
    risk_event: RiskEventRecord


@dataclass(slots=True, frozen=True, kw_only=True)
class BalanceUpdated(Event):
    name: ClassVar[str] = "balance.updated"
    snapshot: BalanceSnapshotRecord


@dataclass(slots=True, frozen=True, kw_only=True)
class SettingChanged(Event):
    """A global setting changed (kill switch, paused groups, risk limits): stored as it is."""

    name: ClassVar[str] = "setting.changed"
    setting: AppSettingRecord


@dataclass(slots=True, frozen=True, kw_only=True)
class SessionRunChanged(Event):
    """A trading session's run started, moved on (a pair opened, a target was hit) or ended."""

    name: ClassVar[str] = "session.run"
    run: SessionRunRecord


@dataclass(frozen=True, kw_only=True)
class SimulationChanged(Event):
    """A simulation beside a session's run started, moved on or ended (D-92)."""

    name: ClassVar[str] = "simulation.changed"
    simulation: SimulationRecord


@dataclass(frozen=True, kw_only=True)
class SimulationTraded(Event):
    """A simulated trade was decided by the prices. Not a trade: nothing was sent."""

    name: ClassVar[str] = "simulation.trade"
    trade: SimulationTradeRecord


@dataclass(slots=True, frozen=True, kw_only=True)
class AccountChanged(Event):
    """The engine moved between demo and real. Shown live; not stored (the adapter starts on demo
    at every launch, decision D-15)."""

    name: ClassVar[str] = "account.changed"
    account_type: AccountType


@dataclass(slots=True, frozen=True, kw_only=True)
class ConnectionChanged(Event):
    """Telegram/Quotex connectivity. Shown live; not stored."""

    name: ClassVar[str] = "connection.changed"
    component: str
    connected: bool
    detail: str | None = None


@dataclass(slots=True, frozen=True, kw_only=True)
class JobChanged(Event):
    """A price download or a backtest started, moved on or ended (decision D-84). Shown live so
    the Backtest page can refresh; not stored here (the price store keeps its own rows)."""

    name: ClassVar[str] = "job.changed"
    kind: Literal["download", "backtest"]
    job_id: int
    state: str
    detail: str | None = None


# Events that end up as database rows.
PERSISTED_EVENTS: tuple[type[Event], ...] = (
    SignalReceived,
    ChainStarted,
    ChainAdvanced,
    ChainEnded,
    TradeOpened,
    TradeSettled,
    RiskTripped,
    BalanceUpdated,
    SettingChanged,
    SessionRunChanged,
    SimulationChanged,
    SimulationTraded,
)
