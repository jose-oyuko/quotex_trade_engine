"""How a message reaches a person other than by the admin's hands (Phase 37, decision D-88).

The links of Phase 36 are copied by the admin and sent by hand. A *channel* is the other way: it
takes a chat and a text and says whether it arrived. Phase 37 has one, the Telegram bot; email can
be another one, with a domain, without touching the links.
"""

from __future__ import annotations

from typing import Literal, Protocol

type Outcome = Literal["sent", "blocked", "failed"]
type DeliveryResult = Literal["sent", "blocked", "failed", "not_connected", "unavailable"]


class Channel(Protocol):
    @property
    def available(self) -> bool:
        """Whether it can send right now (the bot has a token and Telegram accepted it)."""
        ...

    async def send(self, chat_id: int, text: str) -> Outcome: ...
