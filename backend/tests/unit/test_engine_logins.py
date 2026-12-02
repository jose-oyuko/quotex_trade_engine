"""What the Settings page asks for before the engine can start: one broker's logins (D-75)."""

from __future__ import annotations

from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import Settings
from app.engine.logins import BrokerChoice, LoginItem, broker_choices, person_settings


def items(*present: str) -> list[LoginItem]:
    labels = (
        "Quotex email",
        "Quotex password",
        "Telegram API id",
        "Deriv app id",
        "Deriv demo token",
        "Deriv real token",
    )
    return [
        LoginItem(label, label in present, "dashboard" if label in present else "missing")
        for label in labels
    ]


def test_nothing_stored_offers_either_broker_in_full() -> None:
    assert broker_choices(items()) == [
        BrokerChoice("Deriv", ("Deriv app id", "Deriv demo token")),
        BrokerChoice("Quotex", ("Quotex email", "Quotex password")),
    ]


def test_a_deriv_token_without_the_app_id_asks_only_for_the_app_id_first() -> None:
    assert broker_choices(items("Deriv demo token")) == [
        BrokerChoice("Deriv", ("Deriv app id",)),
        BrokerChoice("Quotex", ("Quotex email", "Quotex password")),
    ]


def test_the_closest_broker_comes_first() -> None:
    choices = broker_choices(items("Quotex email", "Deriv real token"))
    assert choices[0] == BrokerChoice("Quotex", ("Quotex password",))


def test_one_ready_broker_is_enough_and_telegram_is_never_asked_for() -> None:
    assert broker_choices(items("Deriv app id", "Deriv demo token")) == []
    assert broker_choices(items("Quotex email", "Quotex password")) == []


# --- whose logins (Phase 35, decision D-87) ---


def installation_settings(tmp_path: Path) -> Settings:
    """What `.env` gives the server: the admin's logins, and their Telegram session file."""
    (tmp_path / "telegram.session").write_text("the admin's telegram login")
    return Settings(  # type: ignore[call-arg]
        _env_file=None,
        data_dir=tmp_path,
        quotex_email="admin@example.com",
        quotex_password="admins-password",
        quotex_session="admins-session",
        telegram_api_id=111,
        telegram_api_hash="admins-hash",
        telegram_session="admins-telegram-session",
        telegram_phone="+254700000000",
        deriv_app_id="1234",
        deriv_token_demo="admins-demo-token",
        deriv_token_real="admins-real-token",
        quotex_host="qxbroker.example",
    )


def test_the_admin_sees_the_installations_settings_as_they_are(tmp_path: Path) -> None:
    settings = installation_settings(tmp_path)
    assert person_settings(settings, is_admin=True, user_id=1) is settings


def test_anybody_else_sees_none_of_the_admins_logins(tmp_path: Path) -> None:
    mine = installation_settings(tmp_path)
    theirs = person_settings(mine, is_admin=False, user_id=7)
    for field in (
        "quotex_email",
        "quotex_password",
        "quotex_session",
        "telegram_api_id",
        "telegram_api_hash",
        "telegram_session",
        "telegram_phone",
        "deriv_app_id",
        "deriv_token_demo",
        "deriv_token_real",
    ):
        assert getattr(theirs, field) is None, field
    assert mine.quotex_email is not None  # the installation's own settings are untouched


def test_anybody_else_gets_a_folder_of_their_own_and_shares_the_rest(tmp_path: Path) -> None:
    mine = installation_settings(tmp_path)
    theirs = person_settings(mine, is_admin=False, user_id=7)
    assert theirs.data_dir == tmp_path / "people" / "7"
    assert person_settings(mine, is_admin=False, user_id=8).data_dir != theirs.data_dir
    # what is about the network and the machine, not about a login, is the same for everybody
    assert theirs.quotex_host == mine.quotex_host
    assert theirs.max_running_engines == mine.max_running_engines


async def test_the_installations_telegram_session_file_is_the_admins_alone(
    tmp_path: Path, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    from app.core.clock import SystemClock
    from app.engine.logins import login_items
    from app.vault.crypto import Cipher, generate_key
    from app.vault.store import SecretStore
    from tests.factories import OTHER_ID, OWNER_ID

    mine = Settings(_env_file=None, data_dir=tmp_path)  # type: ignore[call-arg]
    (tmp_path / "telegram.session").write_text("the admin's telegram login")
    cipher = Cipher(generate_key())

    async def telegram(person: int, *, admin: bool) -> str:
        vault = SecretStore(session_factory, cipher, SystemClock(), person)
        seen = await login_items(person_settings(mine, is_admin=admin, user_id=person), vault)
        return next(i.source for i in seen if i.label == "Telegram login")

    assert await telegram(OWNER_ID, admin=True) == ".session file"
    assert await telegram(OTHER_ID, admin=False) == "missing"
