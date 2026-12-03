"""Everything Telegram-related. Only `telethon_source.py` imports Telethon."""

from app.telegram.bot_api import (
    BotApi,
    BotApiError,
    BotApiFactory,
    BotIdentity,
    BotUpdate,
    HttpBotApi,
    token_looks_valid,
)
from app.telegram.fake import FakeTelegramSource
from app.telegram.fake_bot import FakeBotApi
from app.telegram.listener import ListenerState, TelegramListener
from app.telegram.source import (
    DialogInfo,
    DialogKind,
    MessageHandler,
    PasswordRequiredError,
    TelegramError,
    TelegramLoginError,
    TelegramNotConfiguredError,
    TelegramSource,
)

__all__ = [
    "BotApi",
    "BotApiError",
    "BotApiFactory",
    "BotIdentity",
    "BotUpdate",
    "DialogInfo",
    "DialogKind",
    "FakeBotApi",
    "FakeTelegramSource",
    "HttpBotApi",
    "ListenerState",
    "MessageHandler",
    "PasswordRequiredError",
    "TelegramError",
    "TelegramListener",
    "TelegramLoginError",
    "TelegramNotConfiguredError",
    "TelegramSource",
    "token_looks_valid",
]
