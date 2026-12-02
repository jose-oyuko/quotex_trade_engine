"""Stored logins from before there were people (decision D-87, Phase 34).

They were sealed with the secret's name only (`v1`). At start-up the admin's are sealed again for
the admin (`v2`, bound to the person and the name). Until then nobody can read them as their own,
so a value copied into somebody else's row cannot be read either.
"""

from __future__ import annotations

import base64
import os
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.clock import SystemClock
from app.db.models import StoredSecret
from app.vault.crypto import Cipher, generate_key, parse_key
from app.vault.errors import SecretUnreadableError
from app.vault.store import SecretStore
from tests.api_support import running_api
from tests.factories import NOW, OTHER_ID, OWNER_ID

Factory = async_sessionmaker[AsyncSession]
KEY = generate_key()


def legacy_value(plain: str, name: str, key: str = KEY) -> str:
    """What the code before Phase 34 stored: the name alone was bound."""
    nonce = os.urandom(12)
    sealed = AESGCM(parse_key(key)).encrypt(nonce, plain.encode(), name.encode())
    return "v1." + base64.urlsafe_b64encode(nonce + sealed).decode("ascii")


async def put_legacy(factory: Factory, person: int, name: str, plain: str) -> None:
    async with factory.begin() as db:
        db.add(
            StoredSecret(
                user_id=person,
                name=name,
                ciphertext=legacy_value(plain, name),
                created_at=NOW,
                updated_at=NOW,
            )
        )


def store_for(factory: Factory, person: int, key: str | None = KEY) -> SecretStore:
    return SecretStore(factory, Cipher(key), SystemClock(), person)


async def test_an_old_login_is_unreadable_until_it_is_sealed_again_and_then_reads_as_before(
    session_factory: Factory,
) -> None:
    await put_legacy(session_factory, OWNER_ID, "quotex_password", "old secret")
    await put_legacy(session_factory, OWNER_ID, "quotex_email", "me@example.com")
    owner = store_for(session_factory, OWNER_ID)
    with pytest.raises(SecretUnreadableError):
        await owner.get("quotex_password")

    assert await owner.reseal_legacy() == 2
    assert await owner.get("quotex_password") == "old secret"
    assert await owner.get("quotex_email") == "me@example.com"
    async with session_factory() as db:
        stored = list(await db.scalars(select(StoredSecret.ciphertext)))
    assert all(text.startswith("v2.") for text in stored)
    assert await owner.reseal_legacy() == 0  # nothing left to do


async def test_sealing_again_touches_only_that_persons_logins(session_factory: Factory) -> None:
    await put_legacy(session_factory, OWNER_ID, "quotex_password", "mine")
    await put_legacy(session_factory, OTHER_ID, "quotex_password", "theirs")
    assert await store_for(session_factory, OWNER_ID).reseal_legacy() == 1
    async with session_factory() as db:
        rows = {row.user_id: row.ciphertext for row in await db.scalars(select(StoredSecret))}
    assert rows[OWNER_ID].startswith("v2.") and rows[OTHER_ID].startswith("v1.")


async def test_a_login_copied_to_somebody_else_cannot_be_read_even_after_sealing(
    session_factory: Factory,
) -> None:
    await put_legacy(session_factory, OWNER_ID, "quotex_password", "mine")
    owner = store_for(session_factory, OWNER_ID)
    await owner.reseal_legacy()
    async with session_factory.begin() as db:
        sealed = await db.scalar(select(StoredSecret.ciphertext))
        assert sealed is not None
        db.add(
            StoredSecret(
                user_id=OTHER_ID,
                name="quotex_password",
                ciphertext=sealed,
                created_at=NOW,
                updated_at=NOW,
            )
        )
    with pytest.raises(SecretUnreadableError):
        await store_for(session_factory, OTHER_ID).get("quotex_password")


async def test_without_a_usable_key_nothing_is_touched(session_factory: Factory) -> None:
    await put_legacy(session_factory, OWNER_ID, "quotex_password", "old secret")
    assert await store_for(session_factory, OWNER_ID, key=None).reseal_legacy() == 0
    async with session_factory() as db:
        assert (await db.scalar(select(StoredSecret.ciphertext)) or "").startswith("v1.")


async def test_a_wrong_key_leaves_an_old_login_as_it_was(session_factory: Factory) -> None:
    await put_legacy(session_factory, OWNER_ID, "quotex_password", "old secret")
    assert await store_for(session_factory, OWNER_ID, key=generate_key()).reseal_legacy() == 0
    async with session_factory() as db:
        assert (await db.scalar(select(StoredSecret.ciphertext)) or "").startswith("v1.")


async def test_the_application_seals_the_admins_old_logins_again_when_it_starts(
    tmp_path: Path,
) -> None:
    async def seed(factory: Factory) -> None:
        await put_legacy(factory, OWNER_ID, "deriv_app_id", "98765")

    async with running_api(tmp_path, seed=seed, secret_key=KEY) as rig:
        assert await rig.ws.vault.get("deriv_app_id") == "98765"
        listed = (await rig.client.get("/api/v1/secrets")).json()["items"]
        item = next(i for i in listed if i["name"] == "deriv_app_id")
        assert item["is_set"] is True and item["readable"] is True
