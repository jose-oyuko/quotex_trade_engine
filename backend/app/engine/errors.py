"""Errors raised by the owner's controls."""

from __future__ import annotations

from app.core.errors import DomainError


class ControlError(DomainError):
    """A control (pause, stop, switch account...) cannot be carried out."""


class UnknownChainError(ControlError):
    """No running chain has that id (it may just have ended)."""


class TelegramNotConnectedError(ControlError):
    """Something that needs the Telegram connection was asked for while it is down."""


class AccountSwitchRefusedError(ControlError):
    """Switching between demo and real while trades or chains are running is refused: their stakes
    and results belong to the account they started on."""


class EngineBusyError(ControlError):
    """The engine is already being started, stopped or restarted."""


class EngineStartError(ControlError):
    """The engine could not be started; the message says why, in words for the owner."""


class EngineLimitError(ControlError):
    """The server already runs as many engines as `MAX_RUNNING_ENGINES` allows (Phase 35)."""


class RealTradingInUseError(ControlError):
    """Real-money trading cannot be switched off while the REAL account is the one in use."""


class SessionRunActiveError(ControlError):
    """A trading session is running: only one runs at a time, and the account cannot be switched
    nor the session edited meanwhile."""


class NoActiveRunError(ControlError):
    """There is no run in progress to stop."""


class SessionNotLoadedError(ControlError):
    """The running engine does not know the session (it was saved a moment ago, or the engine is
    starting)."""


class BrokerSwitchRefusedError(ControlError):
    """A broker cannot be switched off while something trades on it (open trades, running chains,
    a running session), or switched on without its login (decision D-81)."""


class BrokerOffError(ControlError):
    """Something was asked of a broker the owner switched off (decision D-81)."""
