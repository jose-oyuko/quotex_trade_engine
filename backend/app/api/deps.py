"""FastAPI dependencies: how a request handler gets at the application's parts.

Everything that belongs to one person comes from `get_workspace`, which is the workspace of the
person who made the request (decision D-87). A handler is never handed another person's parts.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.errors import ApiError
from app.api.snapshot import SnapshotBuilder
from app.auth.accounts import AccountService
from app.auth.service import SESSION_COOKIE, AuthService, UserInfo
from app.core.config import Settings
from app.domain.enums import UserRole
from app.engine.controller import EngineController
from app.engine.engine import Engine
from app.people import PeopleService
from app.services.app_config import ConfigService
from app.services.backtests import BacktestService
from app.services.bot import BotService
from app.services.deriv import DerivService
from app.services.env_import import EnvImportService
from app.services.groups import GroupService
from app.services.live import LiveState
from app.services.market import MarketService
from app.services.patterns import PatternService
from app.services.price_history import PriceHistoryService
from app.services.quotex_login import QuotexLoginService
from app.services.risk_settings import RiskSettingsService
from app.services.sessions import SessionService
from app.services.telegram_login import TelegramLoginService
from app.vault.store import SecretStore
from app.workspace import Workspace, WorkspaceRegistry


async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
    """One short read session per request."""
    factory = request.app.state.session_factory
    if factory is None:
        raise ApiError(503, "unavailable", "The application is still starting.")
    async with factory() as session:
        yield session


async def current_user(request: Request) -> UserInfo:
    """The logged-in user, or a 401. Every route except `/health` and `/auth/*` depends on this
    (it is attached where the routers are included, in `app/main.py`)."""
    auth: AuthService | None = request.app.state.auth
    if auth is None:
        raise ApiError(503, "unavailable", "The application is still starting.")
    user = await auth.authenticate(request.cookies.get(SESSION_COOKIE))
    if user is None:
        raise ApiError(401, "not_authenticated", "Log in to continue.")
    return user


CurrentUserDep = Annotated[UserInfo, Depends(current_user)]


async def get_workspace(request: Request, user: CurrentUserDep) -> Workspace:
    """The working parts of the person who made the request."""
    registry: WorkspaceRegistry | None = request.app.state.workspaces
    if registry is None:
        raise ApiError(503, "unavailable", "The application is still starting.")
    return await registry.get(user)


WorkspaceDep = Annotated[Workspace, Depends(get_workspace)]


async def require_admin(user: CurrentUserDep) -> UserInfo:
    """Only the admin. For what belongs to the whole installation (decision D-87)."""
    if user.role is not UserRole.ADMIN:
        raise ApiError(403, "admin_only", "Only the admin can do this.")
    return user


AdminDep = Annotated[UserInfo, Depends(require_admin)]


def get_engine(workspace: WorkspaceDep) -> Engine | None:
    """The person's trading engine, or None when it is not running."""
    return workspace.trading


def require_engine(workspace: WorkspaceDep) -> Engine:
    engine = workspace.trading
    if engine is None:
        raise ApiError(
            503,
            "engine_not_running",
            "The trading engine is not running. Start it on the Settings page.",
        )
    return engine


def get_settings_dep(workspace: WorkspaceDep) -> Settings:
    """The settings as this person sees them: without the admin's `.env` logins (Phase 35)."""
    return workspace.settings()


def get_live(workspace: WorkspaceDep) -> LiveState:
    return workspace.live


def get_groups(workspace: WorkspaceDep) -> GroupService:
    return workspace.groups


def get_sessions(workspace: WorkspaceDep) -> SessionService:
    return workspace.sessions


def get_patterns(workspace: WorkspaceDep) -> PatternService:
    return workspace.patterns


def get_risk_settings(workspace: WorkspaceDep) -> RiskSettingsService:
    return workspace.risk_settings


def get_snapshots(workspace: WorkspaceDep) -> SnapshotBuilder:
    return workspace.snapshots


def get_auth(request: Request) -> AuthService:
    auth: AuthService = request.app.state.auth
    return auth


def get_accounts(request: Request) -> AccountService:
    accounts: AccountService = request.app.state.accounts
    return accounts


def get_people(request: Request) -> PeopleService:
    people: PeopleService = request.app.state.people
    return people


def get_bot(request: Request) -> BotService:
    bot: BotService = request.app.state.bot
    return bot


def get_telegram_login(workspace: WorkspaceDep) -> TelegramLoginService:
    return workspace.telegram_login


def get_env_import(workspace: WorkspaceDep, _admin: AdminDep) -> EnvImportService:
    """Importing the logins in the server's `.env` is the admin's: they are the installation's."""
    return workspace.env_import


def get_quotex_login(workspace: WorkspaceDep) -> QuotexLoginService:
    return workspace.quotex_login


def get_deriv(workspace: WorkspaceDep) -> DerivService:
    return workspace.deriv


def get_price_history(request: Request) -> PriceHistoryService:
    service: PriceHistoryService = request.app.state.prices
    return service


def get_backtests(workspace: WorkspaceDep) -> BacktestService:
    return workspace.backtests


def get_market(request: Request) -> MarketService:
    service: MarketService = request.app.state.market
    return service


def get_controller(workspace: WorkspaceDep) -> EngineController:
    return workspace.controller


def get_config(request: Request, _admin: AdminDep) -> ConfigService:
    """The installation's settings (log level, Quotex host...): the admin's."""
    config: ConfigService = request.app.state.config
    return config


def get_vault(workspace: WorkspaceDep) -> SecretStore:
    return workspace.vault


SessionDep = Annotated[AsyncSession, Depends(get_session)]
EngineDep = Annotated[Engine | None, Depends(get_engine)]
RunningEngineDep = Annotated[Engine, Depends(require_engine)]
SettingsDep = Annotated[Settings, Depends(get_settings_dep)]
LiveDep = Annotated[LiveState, Depends(get_live)]
GroupsDep = Annotated[GroupService, Depends(get_groups)]
SessionsDep = Annotated[SessionService, Depends(get_sessions)]
PatternsDep = Annotated[PatternService, Depends(get_patterns)]
RiskSettingsDep = Annotated[RiskSettingsService, Depends(get_risk_settings)]
SnapshotsDep = Annotated[SnapshotBuilder, Depends(get_snapshots)]
AuthDep = Annotated[AuthService, Depends(get_auth)]
AccountsDep = Annotated[AccountService, Depends(get_accounts)]
PeopleDep = Annotated[PeopleService, Depends(get_people)]
BotDep = Annotated[BotService, Depends(get_bot)]
EnvImportDep = Annotated[EnvImportService, Depends(get_env_import)]
QuotexLoginDep = Annotated[QuotexLoginService, Depends(get_quotex_login)]
DerivDep = Annotated[DerivService, Depends(get_deriv)]
TelegramLoginDep = Annotated[TelegramLoginService, Depends(get_telegram_login)]
ControllerDep = Annotated[EngineController, Depends(get_controller)]
ConfigDep = Annotated[ConfigService, Depends(get_config)]
VaultDep = Annotated[SecretStore, Depends(get_vault)]
PriceHistoryDep = Annotated[PriceHistoryService, Depends(get_price_history)]
BacktestsDep = Annotated[BacktestService, Depends(get_backtests)]
MarketDep = Annotated[MarketService, Depends(get_market)]
