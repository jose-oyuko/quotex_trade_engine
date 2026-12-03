"""The people of the installation, as the admin sees and manages them (Phase 36, decision D-87).

What the admin sees of a person is their **status**: whether the account is active, when they were
last seen, whether their engine runs, on the demo or the REAL account, and which brokers are
connected. Never their trades, balances, groups or logins. Deactivating a person does what the
account service cannot do alone: it closes their live feed and stops their engine.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass

import structlog

from app.auth.accounts import AccountService, Person
from app.auth.service import UserInfo
from app.domain.enums import AccountType
from app.engine.errors import ControlError, EngineBusyError
from app.workspace import Workspace, WorkspaceRegistry

log = structlog.get_logger()

BROKERS = ("quotex", "deriv")

# What the Telegram bot says (only to a person who connected it): account notices, nothing else.
DEACTIVATED_TEXT = (
    "Your Quotex Trade Engine account was deactivated by the person who runs it. "
    "You are logged out and your engine is stopped; your data is kept."
)
REACTIVATED_TEXT = (
    "Your Quotex Trade Engine account is active again. You can log in; your engine stays off "
    "until you start it."
)


@dataclass(slots=True, frozen=True)
class PersonStatus:
    person: Person
    engine_running: bool
    account_type: AccountType
    brokers_connected: tuple[str, ...]


def _status(person: Person, workspace: Workspace | None) -> PersonStatus:
    if workspace is None:  # never logged in since the application started: nothing is running
        return PersonStatus(person, False, AccountType.DEMO, ())
    connections = workspace.live.connections
    running = workspace.trading is not None
    connected = tuple(
        name for name in BROKERS if running and (c := connections.get(name)) and c.connected
    )
    return PersonStatus(person, running, workspace.live.account_type, connected)


class PeopleService:
    def __init__(self, accounts: AccountService, registry: WorkspaceRegistry) -> None:
        self._accounts = accounts
        self._registry = registry

    async def overview(self) -> list[PersonStatus]:
        return [
            _status(person, self._registry.peek(person.info.id))
            for person in await self._accounts.people()
        ]

    async def status_of(self, user_id: int) -> PersonStatus:
        for status in await self.overview():
            if status.person.info.id == user_id:
                return status
        raise LookupError(user_id)

    async def deactivate(self, admin: UserInfo, user_id: int) -> UserInfo:
        """No login, no session, no live feed, and the engine stopped (what is open at the broker
        settles there). Their data stays; reactivating brings the account back with the engine
        off until they start it."""
        info = await self._accounts.set_active(admin, user_id, False)
        self._accounts.notify(user_id, DEACTIVATED_TEXT)
        workspace = self._registry.peek(user_id)
        if workspace is not None:
            workspace.hub.close_clients()
            await self._stop_engine(workspace)
        return info

    async def reactivate(self, admin: UserInfo, user_id: int) -> UserInfo:
        info = await self._accounts.set_active(admin, user_id, True)
        self._accounts.notify(user_id, REACTIVATED_TEXT)
        return info

    async def sign_out(self, user_id: int) -> UserInfo:
        """Every browser of the person is logged out and their live feeds closed."""
        info = await self._accounts.sign_out(user_id)
        workspace = self._registry.peek(user_id)
        if workspace is not None:
            workspace.hub.close_clients()
        return info

    @staticmethod
    async def _stop_engine(workspace: Workspace) -> None:
        for _ in range(40):
            try:
                await workspace.controller.stop()
            except EngineBusyError:
                await asyncio.sleep(0.25)  # being started or stopped right now: wait, then stop it
            except ControlError:
                log.warning("engine_stop_refused", user=workspace.user_id, exc_info=True)
                return
            else:
                return
        log.warning("engine_still_busy", user=workspace.user_id)
