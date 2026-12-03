"""The people of the installation: the admin's page (Phase 36, decisions D-87, D-88).

Everything here is admin only. The admin sees each person's status (never their trades, balances or
logins), invites people, answers "Forgot password?" with a reset link, and deactivates or
reactivates accounts. The links are copied by hand: a new link's address is shown once.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, status

from app.api.deps import AccountsDep, BotDep, CurrentUserDep, PeopleDep, require_admin
from app.api.linkurls import link_base, link_url
from app.api.schemas.users import (
    InvitationIn,
    LinkCreatedOut,
    LinkOut,
    LinksOut,
    PeopleOut,
    PersonOut,
    ResetLinkIn,
    ResetRequestOut,
    SendResetOut,
)
from app.auth.accounts import LinkInfo
from app.domain.enums import LinkKind
from app.people import PersonStatus

router = APIRouter(tags=["people"], dependencies=[Depends(require_admin)])


def person_out(status_: PersonStatus) -> PersonOut:
    person, info = status_.person, status_.person.info
    return PersonOut(
        id=info.id,
        username=info.username,
        role=info.role,
        active=info.active,
        created_at=person.created_at,
        last_seen_at=person.last_seen_at,
        telegram_username=info.telegram_username,
        telegram_connected=info.telegram_connected,
        telegram_blocked=info.telegram_blocked,
        engine_running=status_.engine_running,
        account_type=status_.account_type,
        brokers_connected=list(status_.brokers_connected),
        reset_requested=person.open_request is not None,
    )


def link_out(link: LinkInfo) -> LinkOut:
    return LinkOut(
        id=link.id,
        kind=link.kind,
        note=link.note,
        created_at=link.created_at,
        expires_at=link.expires_at,
        state=link.state,
        created_by=link.created_by,
        user=link.user,
        used_by=link.used_by,
        used_at=link.used_at,
    )


@router.get("/users", response_model=PeopleOut)
async def list_people(people: PeopleDep, accounts: AccountsDep) -> PeopleOut:
    """Every account and its status, and the "Forgot password?" requests waiting for a link."""
    return PeopleOut(
        people=[person_out(s) for s in await people.overview()],
        requests=[
            ResetRequestOut(
                id=r.id,
                user_id=r.user_id,
                username=r.username,
                telegram_username=r.telegram_username,
                telegram_connected=r.telegram_connected,
                requested_at=r.requested_at,
            )
            for r in await accounts.requests()
        ],
    )


@router.post("/users/{user_id}/deactivate", response_model=PersonOut)
async def deactivate(user_id: int, admin: CurrentUserDep, people: PeopleDep) -> PersonOut:
    """Sign the person out at once (every browser and live feed), stop their engine (what is open at
    the broker settles there) and refuse their login. Their data stays. 409 for the admin."""
    await people.deactivate(admin, user_id)
    return person_out(await people.status_of(user_id))


@router.post("/users/{user_id}/reactivate", response_model=PersonOut)
async def reactivate(user_id: int, admin: CurrentUserDep, people: PeopleDep) -> PersonOut:
    """Let the person log in again. Their engine stays off until they start it."""
    await people.reactivate(admin, user_id)
    return person_out(await people.status_of(user_id))


@router.post("/users/{user_id}/sign-out", response_model=PersonOut)
async def sign_out(user_id: int, people: PeopleDep) -> PersonOut:
    """Log the person out everywhere (they log in again)."""
    await people.sign_out(user_id)
    return person_out(await people.status_of(user_id))


@router.post(
    "/users/{user_id}/reset-link",
    response_model=LinkCreatedOut,
    status_code=status.HTTP_201_CREATED,
)
async def make_reset_link(
    user_id: int,
    admin: CurrentUserDep,
    accounts: AccountsDep,
    request: Request,
    body: ResetLinkIn | None = None,
) -> LinkCreatedOut:
    """A one-time link for a new password, to send to the person (it also answers their "Forgot
    password?"). Shown once. 409 for the admin: their password is changed on the machine."""
    link, secret = await accounts.create_reset(admin, user_id, hours=(body or ResetLinkIn()).hours)
    return LinkCreatedOut(link=link_out(link), url=link_url(request, "/reset", secret))


@router.post("/users/{user_id}/reset-link/send", response_model=SendResetOut)
async def send_reset_link(
    user_id: int,
    admin: CurrentUserDep,
    accounts: AccountsDep,
    request: Request,
    body: ResetLinkIn | None = None,
) -> SendResetOut:
    """ "Send by Telegram": make a reset link and have the bot send it to the person's chat. The
    link is not shown to the admin. If it could not be sent (the person blocked the bot, the bot is
    off) nothing is left over and the answer says why: copy a link instead."""
    outcome = await accounts.send_reset(
        admin, user_id, origin=link_base(request), hours=(body or ResetLinkIn()).hours
    )
    return SendResetOut(outcome=outcome, message=_SEND_MESSAGES[outcome])


_SEND_MESSAGES = {
    "sent": "The link was sent to their Telegram.",
    "blocked": "Telegram refused it: they blocked the bot. Copy a link and send it yourself.",
    "failed": "The bot could not send it. Copy a link and send it yourself.",
    "not_connected": "They have not connected their Telegram. Copy a link and send it yourself.",
    "unavailable": "The Telegram bot is off. Copy a link and send it yourself.",
}


@router.post("/users/requests/{request_id}/dismiss", status_code=status.HTTP_204_NO_CONTENT)
async def dismiss_request(request_id: int, accounts: AccountsDep) -> None:
    """Forget a "Forgot password?" request without sending anything."""
    await accounts.dismiss_request(request_id)


@router.post("/invitations", response_model=LinkCreatedOut, status_code=status.HTTP_201_CREATED)
async def invite(
    body: InvitationIn,
    admin: CurrentUserDep,
    accounts: AccountsDep,
    bot: BotDep,
    request: Request,
) -> LinkCreatedOut:
    """A one-time invitation, to send by hand. Shown once: only a hash is kept. With the Telegram
    bot working it comes with a second address that opens the bot (`telegram_url`); either one
    uses the invitation up."""
    link, secret = await accounts.create_invitation(
        admin, note=body.note, hours=body.hours, origin=link_base(request)
    )
    return LinkCreatedOut(
        link=link_out(link),
        url=link_url(request, "/invite", secret),
        telegram_url=bot.start_url(secret),
    )


@router.get("/links", response_model=LinksOut)
async def list_links(
    accounts: AccountsDep, kind: Annotated[LinkKind, Query()] = LinkKind.INVITE
) -> LinksOut:
    """The newest invitations (or reset links) with their state: pending, used, expired or
    cancelled. The secrets are not here: they are shown once, when the link is made."""
    return LinksOut(items=[link_out(link) for link in await accounts.links(kind)])


@router.post("/links/{link_id}/cancel", response_model=LinkOut)
async def cancel_link(link_id: int, accounts: AccountsDep) -> LinkOut:
    """Cancel a link that has not been used yet. 409 if it was used, expired or cancelled."""
    return link_out(await accounts.cancel_link(link_id))
