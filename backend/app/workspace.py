"""One person's working parts, and the registry that builds them on demand (decision D-87).

Everything that used to exist once for the whole application (the engine and its controller, the
live picture, the WebSocket hub, the stored logins, the services behind the dashboard's pages) now
exists once per person. A `Workspace` is that bundle for one person. Everything in it is made with
the person's number: the stored logins can open only their secrets, the services read only their
rows, the engine publishes on a bus that stamps their number on every event, and the hub passes on
only events that carry it. Code that handles a request gets the workspace of the person who made
it (`app/api/deps.py`) and has no way to name another.

Shared by everybody, because it holds nothing of anyone's: the event bus, the database writer, the
task supervisor, the price history and the settings of the installation.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import dataclass, field

import structlog
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.api.hub import Hub
from app.api.snapshot import SnapshotBuilder
from app.auth.service import UserInfo
from app.backtest.store import BacktestStore
from app.core.clock import Clock
from app.core.config import Settings
from app.core.tasks import TaskSupervisor
from app.db.recovery import load_recovery_state
from app.db.writer import DBWriter
from app.domain.enums import UserRole
from app.engine.controller import EngineController, EngineState
from app.engine.engine import Engine
from app.engine.errors import EngineLimitError, EngineStartError
from app.engine.flags import EngineFlags
from app.engine.logins import person_settings, resolve_settings
from app.events.bus import EventBus
from app.quotex.base import LoginRequest, QuotexLogin
from app.quotex.factory import new_quotex_login
from app.services.backtests import BacktestService, BacktestSlot
from app.services.deriv import AccountChecker, DerivService
from app.services.env_import import EnvImportService
from app.services.groups import GroupService
from app.services.live import LiveState
from app.services.patterns import PatternService
from app.services.quotex_login import QuotexLoginService
from app.services.risk_settings import RiskSettingsService
from app.services.sessions import SessionService
from app.services.telegram_login import TelegramLoginService
from app.signals.parsers.registry import ParserRegistry
from app.telegram.factory import new_login_source
from app.telegram.source import TelegramSource
from app.vault.crypto import Cipher
from app.vault.store import SecretStore

log = structlog.get_logger()

type EngineBuilder = Callable[[Settings, EventBus, TaskSupervisor], Engine]
type LoginSourceFactory = Callable[[int, str, str | None], TelegramSource]
type QuotexLoginFactory = Callable[[LoginRequest], QuotexLogin]


class EngineSlot:
    """Where a person's running engine is kept, so everything that needs it asks the slot."""

    def __init__(self) -> None:
        self.engine: Engine | None = None


@dataclass(slots=True)
class Workspace:
    user_id: int
    role: UserRole
    vault: SecretStore
    flags: EngineFlags
    controller: EngineController
    settings: Callable[[], Settings]  # as this person sees them (`person_settings`)
    live: LiveState
    snapshots: SnapshotBuilder
    hub: Hub
    groups: GroupService
    sessions: SessionService
    patterns: PatternService
    risk_settings: RiskSettingsService
    env_import: EnvImportService
    deriv: DerivService
    quotex_login: QuotexLoginService
    telegram_login: TelegramLoginService
    backtests: BacktestService
    slot: EngineSlot = field(default_factory=EngineSlot)

    @property
    def trading(self) -> Engine | None:
        """This person's engine, or None when it is not running."""
        return self.slot.engine


class WorkspaceRegistry:
    """Builds a person's workspace the first time it is needed, and keeps it."""

    def __init__(
        self,
        *,
        session_factory: async_sessionmaker[AsyncSession],
        bus: EventBus,
        tasks: TaskSupervisor,
        writer: DBWriter,
        clock: Clock,
        cipher: Cipher,
        settings: Callable[[], Settings],
        version: str,
        engine_builder: EngineBuilder,
        login_source: LoginSourceFactory | None,
        quotex_login: QuotexLoginFactory | None,
        deriv_checker: AccountChecker,
        history_store: BacktestStore,
        backtest_slot: BacktestSlot,
    ) -> None:
        self._sessions = session_factory
        self._bus = bus
        self._tasks = tasks
        self._writer = writer
        self._clock = clock
        self._cipher = cipher
        self._settings = settings
        self._version = version
        self._engine_builder = engine_builder
        self._login_source = login_source
        self._quotex_login = quotex_login
        self._deriv_checker = deriv_checker
        self._history_store = history_store
        self._backtest_slot = backtest_slot
        self._built: dict[int, Workspace] = {}
        self._locks: dict[int, asyncio.Lock] = {}

    def peek(self, user_id: int) -> Workspace | None:
        """The person's workspace if it has been built, without building it."""
        return self._built.get(user_id)

    def admin(self) -> Workspace | None:
        """The first admin's workspace, if built: what the server's own checks look at."""
        return next((w for w in self._built.values() if w.role is UserRole.ADMIN), None)

    def all(self) -> list[Workspace]:
        return list(self._built.values())

    def running_engines(self, *, besides: int | None = None) -> int:
        """How many engines are running or starting, not counting `besides`'s (who is asking)."""
        busy = (EngineState.STARTING, EngineState.RUNNING)
        return sum(
            1
            for workspace in self._built.values()
            if workspace.user_id != besides and workspace.controller.state in busy
        )

    def _admit(self, user_id: int) -> None:
        """One more engine may start only while the server is below its limit."""
        limit = self._settings().max_running_engines
        if self.running_engines(besides=user_id) >= limit:
            raise EngineLimitError(
                f"This server runs at most {limit} engines at the same time, and {limit} are "
                "running. Try again when somebody stops theirs, or ask the admin to raise "
                "MAX_RUNNING_ENGINES (it needs a bigger server)."
            )

    async def get(self, user: UserInfo) -> Workspace:
        """The person's workspace, built now if this is the first time."""
        found = self._built.get(user.id)
        if found is not None:
            return found
        async with self._locks.setdefault(user.id, asyncio.Lock()):
            found = self._built.get(user.id)
            if found is None:
                found = self._built[user.id] = await self._build(user)
        return found

    async def start_wanted_engines(self) -> None:
        """At start-up: the engine of everybody who left theirs running comes back (D-63)."""
        for workspace in self.all():
            controller = workspace.controller
            if not controller.desired:
                log.info("engine_stopped", user=workspace.user_id)
                continue
            try:
                summary = await controller.start()
            except (EngineStartError, EngineLimitError):
                # a missing login, or more engines than the server may run: the application stays up
                # and the dashboard says why
                log.warning("engine_not_started", user=workspace.user_id, error=controller.error)
            else:
                if summary is not None:
                    log.info(
                        "engine_started",
                        user=workspace.user_id,
                        chains_marked_unknown=summary.chains_marked_unknown,
                        trades_marked_unknown=summary.trades_marked_unknown,
                        chains_resumed=summary.chains_resumed,
                        trades_looked_up=summary.trades_looked_up,
                    )

    async def shutdown(self) -> None:
        """Every engine stops first (it publishes its last events), then the hubs let go."""
        for workspace in self.all():
            await workspace.controller.shutdown()
        for workspace in self.all():
            await workspace.hub.stop()

    async def _build(self, user: UserInfo) -> Workspace:
        owner = user.id
        cfg = self._settings()
        # `.env` and the installation's session files are the admin's logins; nobody else sees them.

        def mine() -> Settings:
            return person_settings(
                self._settings(), is_admin=user.role is UserRole.ADMIN, user_id=owner
            )

        bus = self._bus.scoped(owner)  # what this person's parts publish is theirs
        slot = EngineSlot()
        vault = SecretStore(self._sessions, self._cipher, self._clock, owner)
        await vault.reseal_legacy()  # the admin's logins from before there were people (D-87)

        # What the person decided last time (engine running or not, real money allowed or not) is
        # remembered in the database; `.env` only gives the starting value to one who never decided.
        flags = EngineFlags(self._sessions, self._clock, owner)
        stored_desired = await flags.desired()
        stored_real = await flags.allow_real()
        brokers_off = await flags.brokers_off()
        recovery = await load_recovery_state(self._sessions, owner)

        async def build_engine_for(real_allowed: bool) -> Engine:
            resolved = await resolve_settings(mine(), vault, allow_real=real_allowed)
            return self._engine_builder(resolved, bus, self._tasks)

        def set_trading(trading: Engine | None) -> None:
            slot.engine = trading

        controller = EngineController(
            build=build_engine_for,
            recovery=lambda: load_recovery_state(self._sessions, owner),
            flush=self._writer.wait_idle,
            set_trading=set_trading,
            flags=flags,
            bus=bus,
            clock=self._clock,
            desired=bool(stored_desired),  # nothing is started by surprise: only what was left on
            real_allowed=bool(stored_real),
            brokers_off=brokers_off,
            admit=lambda: self._admit(owner),
        )

        # The live picture and the hub listen from before the engine starts, so they see every event
        # it publishes, recovery's included.
        live = LiveState(recovery.app_settings)
        snapshots = SnapshotBuilder(
            settings=cfg,
            version=self._version,
            live=live,
            engine=lambda: slot.engine,
            controller=lambda: controller,
        )
        hub = Hub(
            bus=self._bus,
            user_id=owner,
            live=live,
            snapshots=snapshots,
            clock=self._clock,
            tasks=self._tasks,
            client_queue=cfg.ws_client_queue,
            heartbeat_s=cfg.ws_heartbeat_s,
        )
        hub.start()

        log.info(
            "recovery_loaded",
            user=owner,
            groups=len(recovery.groups),
            open_chains=len(recovery.open_chains),
            unsettled_trades=len(recovery.unsettled_trades),
        )
        return Workspace(
            user_id=owner,
            role=user.role,
            vault=vault,
            flags=flags,
            controller=controller,
            settings=mine,
            live=live,
            snapshots=snapshots,
            hub=hub,
            groups=GroupService(
                self._sessions, self._clock, lambda: slot.engine, ParserRegistry().names, owner
            ),
            sessions=SessionService(self._sessions, self._clock, lambda: slot.engine, owner),
            patterns=PatternService(self._sessions, self._clock, owner),
            risk_settings=RiskSettingsService(bus, self._clock, live, lambda: slot.engine),
            env_import=EnvImportService(vault, mine),
            deriv=DerivService(
                vault=vault,
                settings=mine,
                checker=self._deriv_checker,
                engine=lambda: slot.engine,
            ),
            quotex_login=QuotexLoginService(
                vault=vault,
                settings=mine,
                login_factory=self._quotex_login or new_quotex_login,
                controller=lambda: controller,
                tasks=self._tasks,
                clock=self._clock,
            ),
            telegram_login=TelegramLoginService(
                vault=vault,
                settings=mine,
                source_factory=self._login_source
                or (
                    lambda api_id, api_hash, session: new_login_source(
                        api_id, api_hash, session, clock=self._clock
                    )
                ),
                controller=lambda: controller,
                clock=self._clock,
            ),
            backtests=BacktestService(
                store=self._history_store,
                bus=bus,
                tasks=self._tasks,
                clock=self._clock,
                owner=owner,
                slot=self._backtest_slot,
            ),
            slot=slot,
        )
