"""The Telegram bot that sends invitation and reset links (Phase 37, decision D-88). The
installation's, so the admin's: one bot for everybody."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import BotDep, require_admin
from app.api.schemas.bot import BotOut, BotTokenIn
from app.services.bot import BotStatus

router = APIRouter(tags=["bot"], dependencies=[Depends(require_admin)])


def bot_out(status: BotStatus) -> BotOut:
    return BotOut(
        state=status.state.value,
        username=status.username,
        error=status.error,
        token_set=status.token_set,
    )


@router.get("/bot", response_model=BotOut)
async def get_bot(bot: BotDep) -> BotOut:
    """Whether the bot is off, running, or has a problem. Never the token."""
    return bot_out(bot.status())


@router.put("/bot/token", response_model=BotOut)
async def put_bot_token(body: BotTokenIn, bot: BotDep) -> BotOut:
    """Check the token with Telegram, store it encrypted (needs SECRET_KEY) and start the bot.
    422 if it is not a token or Telegram refuses it, 503 if Telegram cannot be reached."""
    return bot_out(await bot.set_token(body.token))


@router.delete("/bot/token", response_model=BotOut)
async def delete_bot_token(bot: BotDep) -> BotOut:
    """Turn the bot off and forget its token. Fine if there was none."""
    return bot_out(await bot.remove_token())
