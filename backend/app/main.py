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
from app.api.openapi import build_openapi
from app.api.routers import (
    account,
    auth,
    backtests,
    bot,
    brokers,
    chains,
    control,
    deriv,
    engine,
    groups,
    history,
    market,
    patterns,
    prices,
    quotex,
    reports,
    sessions,
    telegram,
    trades,
    users,
)
from app.api.routers import settings as settings_router
from app.api.schemas.common import ErrorBody
from app.api.security import SecurityMiddleware, TokenBucket
from app.api.static import mount_frontend
from app.auth.accounts import AccountService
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
from app.db.writer import DBWriter
from app.domain.enums import UserRole
from app.engine.factory import build_engine, build_price_history, check_deriv_account
from app.events.bus import EventBus
from app.people import PeopleService
from app.services.app_config import ConfigService
from app.services.backtests import BacktestSlot
from app.services.bot import BotService, VaultTokenStore
from app.services.deriv import AccountChecker
from app.services.market import MarketService
from app.services.price_history import PriceHistoryService
from app.telegram import BotApiFactory, HttpBotApi
from app.vault.crypto import Cipher
from app.vault.store import SecretStore
from app.workspace import (
    EngineBuilder,
    LoginSourceFactory,
    QuotexLoginFactory,
    WorkspaceRegistry,
)

VERSION = "0.1.0"
log = structlog.get_logger()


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
    bot_api: BotApiFactory | None = None,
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
        app.state.auth = AuthService(session_factory, clock)
        await app.state.auth.prepare()

        # Past prices for backtests (decision D-84): a file of their own, Deriv's public socket.
        # The prices are everybody's; each backtest is its person's (D-87).
        history_store = BacktestStore(cfg.history_path)
        app.state.prices = PriceHistoryService(
            store=history_store,
            history=(price_history or build_price_history)(cfg, app.state.tasks),
            bus=app.state.bus,
            tasks=app.state.tasks,
            clock=clock,
        )
        await app.state.prices.prepare()
        app.state.market = MarketService(history_store)  # consolidations and trends (D-85)

        # Everything that belongs to one person (their engine, live picture, logins, services) is
        # built per person, here for everybody who has an account and later for anyone who gets one.
        cipher = Cipher(cfg.secret_key.get_secret_value() if cfg.secret_key else None)
        registry = WorkspaceRegistry(
            session_factory=session_factory,
            bus=app.state.bus,
            tasks=app.state.tasks,
            writer=writer,
            clock=clock,
            cipher=cipher,
            settings=lambda: cfg,
            version=VERSION,
            engine_builder=engine_builder,
            login_source=login_source,
            quotex_login=quotex_login,
            deriv_checker=deriv_checker or check_deriv_account,
            history_store=history_store,
            backtest_slot=BacktestSlot(),
        )
        app.state.workspaces = registry
        app.state.accounts = AccountService(app.state.auth, session_factory, clock, app.state.tasks)

        async def admin_vault() -> SecretStore | None:
            admin = next(
                (p for p in await app.state.auth.people() if p.role is UserRole.ADMIN), None
            )
            return None if admin is None else SecretStore(session_factory, cipher, clock, admin.id)

        # The Telegram bot that sends the links (Phase 37): off until the admin types its token.
        app.state.bot = BotService(
            accounts=app.state.accounts,
            tokens=VaultTokenStore(admin_vault),
            api_factory=bot_api or HttpBotApi,
            tasks=app.state.tasks,
        )
        app.state.people = PeopleService(app.state.accounts, registry)
        people = await app.state.auth.people()
        for person in people:
            if person.active:  # a deactivated person's engine stays off
                await registry.get(person)
        admin = next((p for p in people if p.role is UserRole.ADMIN), None)
        if admin is not None:  # backtests from before people were told apart are the admin's
            claimed = await asyncio.to_thread(history_store.claim_unowned_backtests, admin.id)
            if claimed:
                log.info("backtests_claimed", user=admin.id, count=claimed)
        await registry.start_wanted_engines()
        await app.state.bot.start()  # never waits for Telegram

        yield

        # Shutdown runs in reverse order of startup: the engines stop first (they publish the last
        # events), then the writer drains its queue, so those events still reach the database.
        await app.state.bot.stop()
        await registry.shutdown()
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
    app.state.session_factory = None
    app.state.workspaces = None
    app.state.auth = None
    app.state.accounts = None
    app.state.people = None
    app.state.bot = None
    app.state.config = None
    app.state.prices = None
    app.state.market = None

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
        patterns.router,
        chains.router,
        history.router,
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
        users.router,
        bot.router,
        account.router,
    ):
        app.include_router(router, prefix="/api/v1", dependencies=[Depends(current_user)])
    app.include_router(ws.router)  # checks the session itself, before accepting
    mount_frontend(app, settings.frontend_dir)  # last: it answers every other path
    app.openapi = lambda: build_openapi(app)  # type: ignore[method-assign]
    return app


app = create_app()
