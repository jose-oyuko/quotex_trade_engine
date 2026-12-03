"""Request and response bodies of the Telegram bot endpoints (Phase 37)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class BotOut(BaseModel):
    """The bot as the admin sees it. The token is never in an answer."""

    state: Literal["off", "starting", "running", "error"]
    username: str | None = Field(description="The bot's @name, once Telegram has said.")
    error: str | None = Field(description="The last problem, in plain words.")
    token_set: bool


class BotTokenIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: str = Field(min_length=1, max_length=200, description="From @BotFather.")


class TelegramOut(BaseModel):
    """A person's Telegram connection, for the Account page."""

    available: bool = Field(description="The bot is on, so Connect Telegram works.")
    bot_username: str | None
    connected: bool
    blocked: bool = Field(description="Telegram refused the last message: they blocked the bot.")
    telegram_username: str | None


class ConnectOut(BaseModel):
    """Where to open the bot, with a code that works once for a quarter of an hour."""

    url: str
    expires_at: datetime
