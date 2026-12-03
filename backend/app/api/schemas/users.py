"""Request and response bodies of the people, invitation and reset endpoints (Phase 36)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.domain.enums import AccountType, LinkKind, UserRole

Secret = Field(min_length=1, max_length=200, description="The secret of a link.")
Username = Field(min_length=1, max_length=64)
Password = Field(min_length=1, max_length=256)


class PersonOut(BaseModel):
    """What the admin sees of a person: their status, never their trades, balances or logins."""

    id: int
    username: str
    role: UserRole
    active: bool
    created_at: datetime
    last_seen_at: datetime | None
    telegram_username: str | None = Field(description="Where to send them a link, if they said.")
    telegram_connected: bool = Field(description="The bot can write to them (they pressed Start).")
    telegram_blocked: bool = Field(description="Telegram refused a message: they blocked the bot.")
    engine_running: bool
    account_type: AccountType = Field(description="The account their engine is on; demo if off.")
    brokers_connected: list[str]
    reset_requested: bool = Field(description='They used "Forgot password?" and wait for a link.')


class ResetRequestOut(BaseModel):
    id: int
    user_id: int
    username: str
    telegram_username: str | None
    telegram_connected: bool
    requested_at: datetime


class PeopleOut(BaseModel):
    people: list[PersonOut]
    requests: list[ResetRequestOut]


class LinkOut(BaseModel):
    id: int
    kind: LinkKind
    note: str | None
    created_at: datetime
    expires_at: datetime
    state: Literal["pending", "used", "expired", "cancelled"]
    created_by: str
    user: str | None = Field(description="A reset link's person.")
    used_by: str | None = Field(description="The person an invitation made.")
    used_at: datetime | None


class LinksOut(BaseModel):
    items: list[LinkOut]


class LinkCreatedOut(BaseModel):
    """A new link. `url` holds its secret and is shown once: it is not stored and cannot be read
    again, only cancelled and replaced."""

    link: LinkOut
    url: str
    telegram_url: str | None = Field(
        default=None,
        description="An invitation only, when the bot works: opens the bot with the same secret "
        "(`t.me/<bot>?start=...`). Send either address; whichever is used first uses it up.",
    )


class SendResetOut(BaseModel):
    """What happened when the bot was asked to send a reset link."""

    outcome: Literal["sent", "blocked", "failed", "not_connected", "unavailable"]
    message: str


class InvitationIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    note: str | None = Field(default=None, max_length=200, description="Whom it is for.")
    hours: int = Field(default=72, ge=1, le=720, description="How long it works.")


class ResetLinkIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    hours: int = Field(default=1, ge=1, le=720, description="How long it works.")


class LinkCheckIn(BaseModel):
    secret: str = Secret


class LinkPreviewOut(BaseModel):
    """What a person sees when they open a link, before choosing anything."""

    kind: LinkKind
    expires_at: datetime
    invited_by: str
    username: str | None = Field(description="A reset link's person.")


class AcceptIn(BaseModel):
    secret: str = Secret
    username: str = Username
    password: str = Password


class ResetUseIn(BaseModel):
    secret: str = Secret
    password: str = Password


class ForgotIn(BaseModel):
    username: str = Username


class ForgotOut(BaseModel):
    message: str


class ProfileIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    telegram_username: str | None = Field(default=None, max_length=64)
