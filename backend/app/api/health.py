"""Health endpoint: is the application alive, and is anything wrong that the owner must know?

`status` is `ok`, or `degraded` with a plain-language `problems` list: the database is unreachable
or not accepting writes, history was lost to an overflow, or (with the engine running) Telegram or
a broker that an enabled group or session uses is disconnected. The dashboard shows these at the top
of every page.

What it says depends on who asks (decision D-87). A logged-in person gets the state of their own
engine and connections. The server itself (a request addressed to localhost: the Docker health
check, the SSH tunnel) gets the admin's. Anybody else gets only whether the application is up:
`status`, the version and the database, with nothing of anyone's trading.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

import structlog
from fastapi import APIRouter, Request
from pydantic import BaseModel
from sqlalchemy import text

from app.api.schemas.status import ConnectionOut, EngineStatus
from app.api.security import LOOPBACK_HOSTS, host_name
from app.api.snapshot import engine_status
from app.auth.service import SESSION_COOKIE, AuthService
from app.domain.enums import Broker
from app.engine.controller import EngineState
from app.workspace import Workspace, WorkspaceRegistry

router = APIRouter(tags=["health"])
log = structlog.get_logger()


class WriterHealth(BaseModel):
    queue_depth: int
    written: int
    failed: int
    dropped: int
    retrying: bool = False  # the database is down and records are being held back


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    problems: list[str] = []
    version: str
    environment: str
    background_tasks: int
    database: Literal["ok", "unavailable"]
    events_published: int
    writer: WriterHealth | None
    engine: EngineStatus
    telegram: ConnectionOut | None = None  # null until the engine has reported
    quotex: ConnectionOut | None = None
    deriv: ConnectionOut | None = None
    last_event_at: datetime | None = None
    ws_clients: int = 0


async def _workspace_for(request: Request) -> Workspace | None:
    """Whose engine the answer may describe: the logged-in person's, or (for the server's own
    checks) the admin's. None for anybody else."""
    state = request.app.state
    registry: WorkspaceRegistry | None = state.workspaces
    auth: AuthService | None = state.auth
    if registry is None:
        return None
    if auth is not None:
        user = await auth.authenticate(request.cookies.get(SESSION_COOKIE))
        if user is not None:
            return await registry.get(user)
    if host_name(request.headers.get("host", "")).lower() in LOOPBACK_HOSTS:
        return registry.admin()
    return None


def _may_see_details(request: Request, workspace: Workspace | None) -> bool:
    if workspace is not None:
        return True
    return host_name(request.headers.get("host", "")).lower() in LOOPBACK_HOSTS


@router.get("/health", response_model=HealthResponse)
async def health(request: Request) -> HealthResponse:
    """Liveness check. Contains no secrets."""
    state = request.app.state
    writer = state.writer
    workspace = await _workspace_for(request)
    details = _may_see_details(request, workspace)
    live = workspace.live if workspace is not None else None
    connections = live.connections if live is not None else {}

    def component(name: str) -> ConnectionOut | None:
        status = connections.get(name)
        return (
            None
            if status is None
            else ConnectionOut(connected=status.connected, detail=status.detail, since=status.since)
        )

    database = await _database_status(state.engine)
    trading = workspace.trading if workspace is not None else None
    controller = workspace.controller if workspace is not None else None
    engine_running = trading is not None
    problems = _problems(
        database=database,
        writer=writer,
        engine_running=engine_running,
        telegram=connections.get("telegram"),
        brokers={}
        if trading is None
        else {
            broker: connections.get(broker.value)
            for broker in trading.adapters
            # one broker alone is always shown; with two, only one that something trades on;
            # never one the owner switched off, nor one that waits for the owner (said below)
            if (len(trading.adapters) == 1 or broker in trading.brokers_in_use())
            and broker not in trading.switched_off
            and trading.login_problem(broker) is None
        },
        engine_failure=(
            controller.error
            if controller is not None and controller.state is EngineState.FAILED
            else None
        ),
        telegram_enabled=trading is None or trading.telegram_enabled,
    )
    if trading is not None:
        for broker in trading.adapters:
            if (problem := trading.login_problem(broker)) is not None:
                problems.append(f"{broker.label} needs you: {problem}")
    if not details:
        # Anybody else: only whether the application is up. Whether the database and the writer
        # are fine is the installation's, not anyone's trading.
        shared = _problems(
            database=database, writer=writer, engine_running=False, telegram=None, brokers={}
        )
        return HealthResponse(
            status="degraded" if shared else "ok",
            problems=[],
            version=request.app.version,
            environment="",
            background_tasks=0,
            database=database,
            events_published=0,
            writer=None,
            engine=engine_status(None, running=False),
        )
    return HealthResponse(
        status="degraded" if problems else "ok",
        problems=problems,
        version=request.app.version,
        environment=state.settings.environment,
        background_tasks=state.tasks.running,
        database=database,
        events_published=state.bus.published,
        writer=None
        if writer is None
        else WriterHealth(
            queue_depth=writer.queue_depth,
            written=writer.stats.written,
            failed=writer.stats.failed,
            dropped=writer.dropped,
            retrying=writer.retrying,
        ),
        engine=engine_status(controller, running=trading is not None),
        telegram=component("telegram"),
        quotex=component("quotex"),
        deriv=component("deriv"),
        last_event_at=live.last_event_at if live is not None else None,
        ws_clients=workspace.hub.clients if workspace is not None else 0,
    )


def _problems(
    *,
    database: str,
    writer: Any,
    engine_running: bool,
    telegram: Any,
    brokers: dict[Broker, Any],
    engine_failure: str | None = None,
    telegram_enabled: bool = True,
) -> list[str]:
    problems: list[str] = []
    if engine_failure:
        problems.append(f"The trading engine could not start: {engine_failure}")
    if database != "ok":
        problems.append("The database cannot be reached: nothing is being stored.")
    if writer is not None:
        if writer.retrying:
            problems.append(
                "The database is not accepting writes: new records are held in memory and "
                "retried. Check the disk space and that nothing else has the database open."
            )
        if writer.dropped:
            problems.append(
                f"{writer.dropped} events were dropped because the database could not keep up: "
                "some history is missing."
            )
        if writer.stats.failed:
            problems.append(
                f"{writer.stats.failed} records could not be stored. See the log (data/logs)."
            )
    if engine_running:
        for broker, status in brokers.items():
            if status is None or not status.connected:
                problems.append(
                    f"{broker.label} is not connected: no trade can be placed on it until it is."
                )
        if telegram_enabled and (telegram is None or not telegram.connected):
            problems.append("Telegram is not connected: signals are not being read.")
    return problems


async def _database_status(engine: object) -> Literal["ok", "unavailable"]:
    if engine is None:
        return "unavailable"
    try:
        async with engine.connect() as connection:  # type: ignore[attr-defined]
            await connection.execute(text("SELECT 1"))
    except Exception:
        log.warning("health_database_check_failed", exc_info=True)
        return "unavailable"
    return "ok"
