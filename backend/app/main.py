"""FastAPI application and lifespan. Later phases start the engine from the lifespan."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager

import structlog
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

from app.api import health, ws
from app.api.deps import current_user
from app.api.errors import install_error_handlers
from app.api.hub import Hub
from app.api.openapi import build_openapi
from app.api.routers import (
    auth,
    backtests,
    brokers,
    chains,
    control,
    deriv,
    engine,
    groups,
    market,
    prices,
    quotex,
    reports,
    sessions,
    telegram,
    trades,
)
from app.api.routers import settings as settings_router
from app.api.schemas.common import ErrorBody
from app.api.security import SecurityMiddleware, TokenBucket
from app.api.snapshot import SnapshotBuilder
from app.api.static import mount_frontend
from app.auth.service import AuthService
from app.backtest.store import BacktestStore
from app.brokers.history import PriceHistory
from app.core.clock import SystemClock
from app.core.config import Settings, get_settings
from app.core.logging import configure_logging
from app.core.tasks import TaskSupervisor
from app.core.watchdog import LoopWatchdog, chain_stop_signal
from app.db.engine import create_engine, create_session_factory
from app.db.migrations import schema_is_current
from app.db.recovery import load_recovery_state
from app.db.writer import DBWriter
from app.engine.controller import EngineController
from app.engine.engine import Engine
from app.engine.errors import EngineStartError
from app.engine.factory import build_engine, build_price_history, check_deriv_account
from app.engine.flags import EngineFlags
from app.engine.logins import resolve_settings
from app.events.bus import EventBus
from app.quotex.base import LoginRequest, QuotexLogin
from app.quotex.factory import new_quotex_login
from app.services.app_config import ConfigService
from app.services.backtests import BacktestService
from app.services.deriv import AccountChecker, DerivService
from app.services.env_import import EnvImportService
from app.services.groups import GroupService
from app.services.live import LiveState
from app.services.market import MarketService
from app.services.price_history import PriceHistoryService
from app.services.quotex_login import QuotexLoginService
from app.services.risk_settings import RiskSettingsService
from app.services.sessions import SessionService
from app.services.telegram_login import TelegramLoginService
from app.signals.parsers.registry import ParserRegistry
from app.telegram.factory import new_login_source
from app.telegram.source import TelegramSource
from app.vault.crypto import Cipher
from app.vault.store import SecretStore

VERSION = "0.1.0"
log = structlog.get_logger()


type EngineBuilder = Callable[[Settings, EventBus, TaskSupervisor], Engine]
type LoginSourceFactory = Callable[[int, str, str | None], TelegramSource]
type QuotexLoginFactory = Callable[[LoginRequest], QuotexLogin]
type PriceHistoryFactory = Callable[[Settings, TaskSupervisor], PriceHistory]


class DatabaseNotMigratedError(RuntimeError):
    """The database file is missing tables or is behind the code."""


def create_app(
    settings: Settings | None = None,
    *,
    engine_builder: EngineBuilder = build_engine,
    login_source: LoginSourceFactory | None = None,
    quotex_login: QuotexLoginFactory | None = None,
    deriv_checker: AccountChecker | None = None,
    price_history: PriceHistoryFactory | None = None,
) -> FastAPI:
    """Build the application. Tests pass their own settings (and a fake-backed engine builder)."""
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        configure_logging(
            settings.log_level,
            json_output=settings.environment == "production",
            log_file=settings.log_path if settings.log_to_file else None,
            max_bytes=settings.log_max_mb * 1024 * 1024,
            backups=settings.log_backups,
            secrets=settings.secret_values(),
        )
        log.info("startup", environment=settings.environment, host=settings.host)
        # Decision D-80: a frozen loop is reported, and Ctrl+C always ends the program.
        watchdog = LoopWatchdog(asyncio.get_running_loop())
        watchdog.start()
        undo_signals = chain_stop_signal(watchdog)

        settings.data_dir.mkdir(parents=True, exist_ok=True)
        engine = create_engine(settings.database_url)
        if not await schema_is_current(engine):
            await engine.dispose()
            raise DatabaseNotMigratedError(
                "The database is missing or out of date. Run `npm run db:upgrade` "
                "(or `alembic upgrade head` in backend/) and start again."
            )
        session_factory = create_session_factory(engine)
        writer = DBWriter(app.state.bus, session_factory, app.state.tasks)
        writer.start()
        app.state.engine = engine
        app.state.writer = writer
        app.state.session_factory = session_factory

        recovery = await load_recovery_state(session_factory)
        app.state.recovery = recovery

        # What the owner saved in the dashboard wins over `.env` (decision D-58); read once, here.
        clock = SystemClock()
        config = ConfigService(settings, session_factory, clock)
        cfg = await config.effective()
        if cfg.log_level != settings.log_level:
            configure_logging(
                cfg.log_level,
                json_output=cfg.environment == "production",
                log_file=cfg.log_path if cfg.log_to_file else None,
                max_bytes=cfg.log_max_mb * 1024 * 1024,
                backups=cfg.log_backups,
                secrets=cfg.secret_values(),
            )
        app.state.settings = cfg
        app.state.config = config
        app.state.vault = SecretStore(
            session_factory,
            Cipher(cfg.secret_key.get_secret_value() if cfg.secret_key else None),
            clock,
        )

        # The engine is started and stopped by the owner from the dashboard (decision D-63). What
        # the owner decided last time (running or not, real money allowed or not) is remembered in
        # the database; `.env` only gives the starting value to an installation that never decided.
        flags = EngineFlags(session_factory, clock)
        stored_desired = await flags.desired()
        stored_real = await flags.allow_real()
        brokers_off = await flags.brokers_off()

        async def build_engine_for(real_allowed: bool) -> Engine:
            resolved = await resolve_settings(cfg, app.state.vault, allow_real=real_allowed)
            return engine_builder(resolved, app.state.bus, app.state.tasks)

        def set_trading(trading: Engine | None) -> None:
            app.state.trading = trading

        controller = EngineController(
            build=build_engine_for,
            recovery=lambda: load_recovery_state(session_factory),
            flush=writer.wait_idle,
            set_trading=set_trading,
            flags=flags,
            bus=app.state.bus,
            clock=clock,
            desired=bool(stored_desired),  # nothing is started by surprise: only what was left on
            real_allowed=bool(stored_real),
            brokers_off=brokers_off,
        )
        app.state.controller = controller

        # The live picture and the WebSocket hub listen from before the engine starts, so they see
        # every event it publishes, recovery's included.
        live = LiveState(recovery.app_settings)
        snapshots = SnapshotBuilder(
            settings=cfg,
            version=VERSION,
            live=live,
            engine=lambda: app.state.trading,
            controller=lambda: controller,
        )
        hub = Hub(
            bus=app.state.bus,
            live=live,
            snapshots=snapshots,
            clock=clock,
            tasks=app.state.tasks,
            client_queue=cfg.ws_client_queue,
            heartbeat_s=cfg.ws_heartbeat_s,
        )
        hub.start()
        app.state.live = live
        app.state.snapshots = snapshots
        app.state.hub = hub
        app.state.groups = GroupService(
            session_factory, clock, lambda: app.state.trading, ParserRegistry().names
        )
        app.state.sessions = SessionService(session_factory, clock, lambda: app.state.trading)
        app.state.auth = AuthService(session_factory, clock)
        app.state.env_import = EnvImportService(app.state.vault, lambda: cfg)
        app.state.deriv = DerivService(
            vault=app.state.vault,
            settings=lambda: cfg,
            checker=deriv_checker or check_deriv_account,
            engine=lambda: app.state.trading,
        )
        app.state.quotex_login = QuotexLoginService(
            vault=app.state.vault,
            settings=lambda: cfg,
            login_factory=quotex_login or new_quotex_login,
            controller=lambda: controller,
            tasks=app.state.tasks,
            clock=clock,
        )
        app.state.telegram_login = TelegramLoginService(
            vault=app.state.vault,
            settings=lambda: cfg,
            source_factory=login_source
            or (
                lambda api_id, api_hash, session: new_login_source(
                    api_id, api_hash, session, clock=clock
                )
            ),
            controller=lambda: controller,
            clock=clock,
        )
        await app.state.auth.prepare()
        # Past prices for backtests (decision D-84): a file of their own, Deriv's public socket.
        history_store = BacktestStore(cfg.history_path)
        app.state.prices = PriceHistoryService(
            store=history_store,
            history=(price_history or build_price_history)(cfg, app.state.tasks),
            bus=app.state.bus,
            tasks=app.state.tasks,
            clock=clock,
        )
        await app.state.prices.prepare()
        app.state.backtests = BacktestService(
            store=history_store, bus=app.state.bus, tasks=app.state.tasks, clock=clock
        )
        app.state.market = MarketService(history_store)  # consolidations and trends (D-85)
        app.state.risk_settings = RiskSettingsService(
            app.state.bus, clock, live, lambda: app.state.trading
        )
        log.info(
            "recovery_loaded",
            groups=len(recovery.groups),
            open_chains=len(recovery.open_chains),
            unsettled_trades=len(recovery.unsettled_trades),
        )

        if controller.desired:
            try:
                summary = await controller.start()
            except EngineStartError:
                # a missing login, say: the application stays up and the dashboard says why
                log.warning("engine_not_started", error=controller.error)
            else:
                if summary is not None:
                    log.info(
                        "engine_started",
                        chains_marked_unknown=summary.chains_marked_unknown,
                        trades_marked_unknown=summary.trades_marked_unknown,
                        chains_resumed=summary.chains_resumed,
                        trades_looked_up=summary.trades_looked_up,
                    )
        else:
            log.info("engine_stopped", hint="start it on the dashboard's Settings page")

        yield

        # Shutdown runs in reverse order of startup: the engine stops first (it publishes the last
        # events), then the writer drains its queue, so those events still reach the database.
        await controller.shutdown()
        await hub.stop()
        await writer.stop()
        await app.state.tasks.shutdown()
        await engine.dispose()
        undo_signals()
        watchdog.stop()
        log.info("shutdown")

    app = FastAPI(
        title="Quotex Trade Engine",
        version=VERSION,
        lifespan=lifespan,
        responses={status: {"model": ErrorBody} for status in (404, 409, 422, 429, 500, 503)},
    )
    app.state.settings = settings
    app.state.tasks = TaskSupervisor()
    app.state.bus = EventBus()
    app.state.engine = None
    app.state.writer = None
    app.state.trading = None
    app.state.session_factory = None
    app.state.live = None
    app.state.snapshots = None
    app.state.hub = None
    app.state.groups = None
    app.state.sessions = None
    app.state.risk_settings = None
    app.state.auth = None
    app.state.config = None
    app.state.vault = None
    app.state.controller = None
    app.state.telegram_login = None
    app.state.quotex_login = None
    app.state.env_import = None
    app.state.deriv = None
    app.state.prices = None
    app.state.backtests = None

    development = settings.environment == "development"
    app.add_middleware(
        SecurityMiddleware,
        check_host=not settings.allow_public_bind,
        public_hosts=settings.public_host_names,
        extra_origins=frozenset({settings.cors_origin}) if development else frozenset(),
        bucket=TokenBucket(settings.api_command_rate_per_s, settings.api_command_burst),
    )
    if development:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=[settings.cors_origin],
            allow_methods=["*"],
            allow_headers=["Content-Type"],
        )

    if settings.trusted_proxy:
        # Added last, so it runs first: everything after it sees the visitor's address and scheme.
        # Only the proxy's own address is trusted (decision D-86).
        app.add_middleware(ProxyHeadersMiddleware, trusted_hosts=settings.trusted_proxy)

    install_error_handlers(app)
    # Public: the health check and the login routes. Everything else needs a logged-in owner, and
    # `tests/integration/test_api_auth.py` fails if a route is added without that protection.
    for public in (health.router, auth.router):
        app.include_router(public, prefix="/api/v1")
    for router in (
        groups.router,
        sessions.router,
        chains.router,
        trades.trades_router,
        trades.signals_router,
        control.router,
        reports.router,
        telegram.router,
        settings_router.router,
        engine.router,
        quotex.router,
        deriv.router,
        brokers.router,
        prices.router,
        backtests.router,
        market.router,
    ):
        app.include_router(router, prefix="/api/v1", dependencies=[Depends(current_user)])
    app.include_router(ws.router)  # checks the session itself, before accepting
    mount_frontend(app, settings.frontend_dir)  # last: it answers every other path
    app.openapi = lambda: build_openapi(app)  # type: ignore[method-assign]
    return app


app = create_app()
