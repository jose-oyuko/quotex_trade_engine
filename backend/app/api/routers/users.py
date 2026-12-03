"""The people of the installation: the admin's page (Phase 36, decisions D-87, D-88).

Everything here is admin only. The admin sees each person's status (never their trades, balances or
logins), invites people, answers "Forgot password?" with a reset link, and deactivates or
reactivates accounts. The links are copied by hand: a new link's address is shown once.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, status

from app.api.deps import AccountsDep, CurrentUserDep, PeopleDep, require_admin
from app.api.schemas.users import (
    InvitationIn,
    LinkCreatedOut,
    LinkOut,
    LinksOut,
    PeopleOut,
    PersonOut,
    ResetLinkIn,
    ResetRequestOut,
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


def link_url(request: Request, path: str, secret: str) -> str:
    """The address to send. The secret is after `#`, which a browser never sends to a server, so it
    stays out of the logs and out of `Referer` headers (decision D-88). With a public name set, the
    address is that one; otherwise the one the admin is using."""
    names = sorted(request.app.state.settings.public_host_names)
    if names:
        base = f"https://{names[0]}"
    else:
        base = f"{request.url.scheme}://{request.headers.get('host', 'localhost')}"
    return f"{base}{path}#{secret}"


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


@router.post("/users/requests/{request_id}/dismiss", status_code=status.HTTP_204_NO_CONTENT)
async def dismiss_request(request_id: int, accounts: AccountsDep) -> None:
    """Forget a "Forgot password?" request without sending anything."""
    await accounts.dismiss_request(request_id)


@router.post("/invitations", response_model=LinkCreatedOut, status_code=status.HTTP_201_CREATED)
async def invite(
    body: InvitationIn, admin: CurrentUserDep, accounts: AccountsDep, request: Request
) -> LinkCreatedOut:
    """A one-time invitation, to send by hand (Telegram, say). Shown once: only a hash is kept."""
    link, secret = await accounts.create_invitation(admin, note=body.note, hours=body.hours)
    return LinkCreatedOut(link=link_out(link), url=link_url(request, "/invite", secret))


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
