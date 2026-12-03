"""Who is using the dashboard: first-run setup, login, logout and the password.

These are the only routes (besides `/health`) that answer without a session. The session is a random
token in an HttpOnly, SameSite=Strict cookie; the page's JavaScript never sees it.
"""

from __future__ import annotations

from fastapi import APIRouter, Request, Response

from app.api.deps import AccountsDep, AuthDep, CurrentUserDep
from app.api.linkurls import trusted_base
from app.api.schemas.auth import AuthStateOut, LoginIn, PasswordChangeIn, SetupIn, UserOut
from app.api.schemas.users import (
    AcceptIn,
    ForgotIn,
    ForgotOut,
    LinkCheckIn,
    LinkPreviewOut,
    ProfileIn,
    ResetUseIn,
)
from app.auth.service import SESSION_COOKIE, SESSION_LIFETIME, UserInfo
from app.domain.enums import LinkKind

router = APIRouter(prefix="/auth", tags=["auth"])


def client_of(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def _set_cookie(request: Request, response: Response, token: str) -> None:
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=int(SESSION_LIFETIME.total_seconds()),
        httponly=True,
        samesite="strict",
        secure=request.url.scheme == "https",  # plain http only on the owner's own machine
        path="/",
    )


def _out(user: UserInfo) -> UserOut:
    return UserOut(username=user.username, role=user.role, telegram_username=user.telegram_username)


@router.get("/state", response_model=AuthStateOut)
async def get_state(request: Request, response: Response, auth: AuthDep) -> AuthStateOut:
    """Is an owner account still to be created, and is this browser logged in?"""
    response.headers["Cache-Control"] = "no-store"
    state = await auth.state(request.cookies.get(SESSION_COOKIE))
    return AuthStateOut(
        setup_required=state.setup_required,
        authenticated=state.user is not None,
        user=None if state.user is None else _out(state.user),
    )


@router.post("/setup", response_model=UserOut, status_code=201)
async def setup(body: SetupIn, request: Request, response: Response, auth: AuthDep) -> UserOut:
    """Create the owner account (once). The setup code is printed in the application's log."""
    user, token = await auth.setup(
        code=body.setup_code,
        username=body.username,
        password=body.password,
        client=client_of(request),
    )
    _set_cookie(request, response, token)
    return _out(user)


@router.post("/login", response_model=UserOut)
async def login(body: LoginIn, request: Request, response: Response, auth: AuthDep) -> UserOut:
    user, token = await auth.login(
        username=body.username, password=body.password, client=client_of(request)
    )
    _set_cookie(request, response, token)
    return _out(user)


@router.post("/logout", status_code=204)
async def logout(request: Request, response: Response, auth: AuthDep) -> None:
    """End this browser's session. Fine to call when not logged in."""
    await auth.logout(request.cookies.get(SESSION_COOKIE))
    response.delete_cookie(SESSION_COOKIE, path="/")


@router.post("/password", status_code=204)
async def change_password(
    body: PasswordChangeIn, request: Request, user: CurrentUserDep, auth: AuthDep
) -> None:
    """Change the password. Every other logged-in browser is logged out."""
    await auth.change_password(
        user,
        current=body.current_password,
        new=body.new_password,
        keep_token=request.cookies.get(SESSION_COOKIE),
    )


@router.put("/profile", response_model=UserOut)
async def set_profile(body: ProfileIn, user: CurrentUserDep, accounts: AccountsDep) -> UserOut:
    """The person's own Telegram @name, so the admin knows where to send a link. Empty clears it."""
    return _out(await accounts.set_profile(user, telegram_username=body.telegram_username))


# --- links (decisions D-88, D-89): open to whoever holds the secret, which is sent in the body ---


def _preview(preview: object) -> LinkPreviewOut:
    return LinkPreviewOut.model_validate(preview, from_attributes=True)


@router.post("/invitation/check", response_model=LinkPreviewOut)
async def check_invitation(
    body: LinkCheckIn, request: Request, accounts: AccountsDep
) -> LinkPreviewOut:
    """What an invitation is for, if it can still be used. 404 `link_invalid` for every other case
    (never existed, used, expired, cancelled): the same words, so guessing teaches nothing."""
    return _preview(await accounts.preview(body.secret, LinkKind.INVITE, client=client_of(request)))


@router.post("/invitation/accept", response_model=UserOut, status_code=201)
async def accept_invitation(
    body: AcceptIn, request: Request, response: Response, accounts: AccountsDep
) -> UserOut:
    """Make the account the invitation offers and log this browser in as it. The link is used up.
    409 `username_taken`, 422 `invalid_account`, 404 `link_invalid`."""
    user, token = await accounts.accept_invitation(
        body.secret, username=body.username, password=body.password, client=client_of(request)
    )
    _set_cookie(request, response, token)
    return _out(user)


@router.post("/reset/check", response_model=LinkPreviewOut)
async def check_reset(body: LinkCheckIn, request: Request, accounts: AccountsDep) -> LinkPreviewOut:
    """Whose password a reset link sets, if it can still be used (404 `link_invalid` otherwise)."""
    return _preview(await accounts.preview(body.secret, LinkKind.RESET, client=client_of(request)))


@router.post("/reset/use", response_model=UserOut)
async def use_reset(
    body: ResetUseIn, request: Request, response: Response, accounts: AccountsDep
) -> UserOut:
    """Set the new password, end every other session of that person and log this browser in."""
    user, token = await accounts.use_reset(
        body.secret, password=body.password, client=client_of(request)
    )
    _set_cookie(request, response, token)
    return _out(user)


@router.post("/forgot", response_model=ForgotOut)
async def forgot_password(body: ForgotIn, request: Request, accounts: AccountsDep) -> ForgotOut:
    """ "Forgot password?": the admin is told and sends a reset link. The answer is the same whether
    or not the username exists, and at most five requests come from one address in 15 minutes."""
    await accounts.request_reset(
        body.username, client=client_of(request), origin=trusted_base(request)
    )
    return ForgotOut(
        message=(
            "If that account exists, a reset link is on its way: by Telegram if you connected it, "
            "otherwise the admin has been told. Ask them for your reset link: they send it to you."
        )
    )
