"""A person's own Telegram connection (Phase 37, decision D-88): so password links can reach them
without the admin. Everything here is the logged-in person's own."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.api.deps import AccountsDep, BotDep, CurrentUserDep
from app.api.errors import ApiError
from app.api.schemas.bot import ConnectOut, TelegramOut

router = APIRouter(tags=["account"])


async def _telegram(user_id: int, accounts: AccountsDep, bot: BotDep) -> TelegramOut:
    person = next(p for p in await accounts.people() if p.info.id == user_id)
    return TelegramOut(
        available=bot.available,
        bot_username=bot.username,
        connected=person.info.telegram_connected,
        blocked=person.info.telegram_blocked,
        telegram_username=person.info.telegram_username,
    )


@router.get("/account/telegram", response_model=TelegramOut)
async def get_telegram(user: CurrentUserDep, accounts: AccountsDep, bot: BotDep) -> TelegramOut:
    """Whether the bot is on and whether this person is connected to it."""
    return await _telegram(user.id, accounts, bot)


@router.post("/account/telegram/connect", response_model=ConnectOut)
async def connect_telegram(user: CurrentUserDep, accounts: AccountsDep, bot: BotDep) -> ConnectOut:
    """A code to open the bot with: press Start there and this account is connected. It works once,
    for 15 minutes; asking again cancels the earlier one. 503 while the bot is off."""
    if not bot.available:
        raise ApiError(
            503,
            "bot_unavailable",
            "The Telegram bot is not running. Ask the person who runs this server.",
        )
    code, expires = await accounts.create_connect_code(user)
    url = bot.start_url(code)
    if url is None:  # the bot went off between the two lines
        raise HTTPException(status_code=503, detail="The Telegram bot is not running.")
    return ConnectOut(url=url, expires_at=expires)


@router.delete("/account/telegram", response_model=TelegramOut)
async def disconnect_telegram(
    user: CurrentUserDep, accounts: AccountsDep, bot: BotDep
) -> TelegramOut:
    """Stop the bot writing to this person. The next password link goes to the admin instead."""
    await accounts.disconnect_telegram(user)
    return await _telegram(user.id, accounts, bot)
