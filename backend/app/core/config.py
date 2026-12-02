"""Application settings, read from environment variables and an optional `.env` file."""

from __future__ import annotations

from functools import lru_cache
from ipaddress import ip_address, ip_network
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

LOOPBACK_NAMES = frozenset({"localhost"})


class PublicBindRefusedError(ValueError):
    """Raised when the server is asked to listen on a non-loopback address without opt-in."""


def is_loopback_host(host: str) -> bool:
    """True for `localhost` and loopback IP addresses (127.0.0.0/8, ::1)."""
    if host.lower() in LOOPBACK_NAMES:
        return True
    try:
        return ip_address(host).is_loopback
    except ValueError:
        return False


_HOST_NAME_CHARS = frozenset("abcdefghijklmnopqrstuvwxyz0123456789.-")


def parse_public_hosts(value: str) -> frozenset[str]:
    """`a.example, B.example` -> {"a.example", "b.example"}; raises ValueError for anything that is
    not a bare host name (no scheme, port, path or wildcard)."""
    names = frozenset(part.strip().lower() for part in value.split(",") if part.strip())
    for name in names:
        if (
            any(c not in _HOST_NAME_CHARS for c in name)
            or name.startswith((".", "-"))
            or name.endswith((".", "-"))
        ):
            raise ValueError(
                f"PUBLIC_HOSTS: {name!r} is not a bare host name such as 1-2-3-4.sslip.io"
            )
    return names


def normalise_quotex_host(value: str) -> str:
    """A bare lower-case domain name; raises ValueError for anything else."""
    host = value.strip().lower()
    if not host or any(c not in "abcdefghijklmnopqrstuvwxyz0123456789.-" for c in host):
        raise ValueError("QUOTEX_HOST must be a bare domain name such as quotex.com")
    return host


class Settings(BaseSettings):
    """All configuration. Defaults are the safe ones: loopback bind, demo account."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    host: str = "127.0.0.1"
    port: int = 8000
    # The API can place trades. It has a login (decision D-59), but a login alone is not enough on
    # an open network (no HTTPS), so a public bind must still be a deliberate choice.
    allow_public_bind: bool = False
    # Set by the Docker image (decision D-69). Inside a container the application must listen on
    # all addresses for Docker to reach it, but that is not "public": the compose file publishes
    # the port to the host's 127.0.0.1 only. Unlike `allow_public_bind` this does NOT switch off
    # the check that a request is addressed to localhost, so the protection against hostile web
    # pages stays on.
    container: bool = False
    # A public address through a proxy (Phase 33, decision D-86). `public_hosts`: host names served
    # in addition to localhost, comma-separated (e.g. 1-2-3-4.sslip.io); every other name is still
    # refused. `trusted_proxy`: the address (or network) of that proxy, the only place whose
    # X-Forwarded-For / X-Forwarded-Proto are believed, so the application sees the visitor's real
    # address (login throttle, log) and HTTPS (the login cookie is then sent over HTTPS only).
    # Both empty by default: nothing changes on a PC.
    public_hosts: str = ""
    trusted_proxy: str = ""

    environment: Literal["development", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    data_dir: Path = Path("data")
    # Logs also go to a rotating JSON file (decision D-50); the console shows them as before.
    log_to_file: bool = True
    log_max_mb: int = 10
    log_backups: int = 5

    # How many people's trading engines may run at the same time (Phase 35, decision D-87). Each
    # costs memory and a connection to each broker; starting one more is refused with a sentence
    # that says why. Raise it only with a bigger server (docs/OPERATIONS.md).
    max_running_engines: int = Field(default=4, ge=1, le=64)

    # Used by the dev proxy; production serves the frontend from the same origin.
    cors_origin: str = "http://127.0.0.1:5173"

    # The API: commands (anything that changes something) are rate limited, and every dashboard on
    # the WebSocket gets its own bounded queue (a slow one loses its queue, never slows the engine).
    api_command_rate_per_s: float = 10.0
    api_command_burst: int = 40
    ws_client_queue: int = 1000
    ws_heartbeat_s: float = 15.0

    # The built dashboard (`npm run build`), served by the backend when it exists.
    frontend_dir: Path = Path("../frontend/dist")

    # Encrypts the logins stored in the dashboard (decision D-61). 32 random bytes as base64 text;
    # `npm run key:create` (or `npm start`) writes one here. Without it nothing can be stored.
    secret_key: SecretStr | None = None

    # Quotex. Credentials are secrets: SecretStr never shows up in logs or repr().
    quotex_email: SecretStr | None = None
    quotex_password: SecretStr | None = None
    # The login made on the dashboard (text), filled in from the encrypted store when the engine is
    # built (decision D-66). Not meant to be written by hand.
    quotex_session: SecretStr | None = None
    # The broker's domain changes from time to time (the old qxbroker.com stopped resolving).
    quotex_host: str = "quotex.com"
    # Set by the application from the owner's permission, given on the dashboard with the password
    # (decisions D-15, D-64), with `model_copy(update=...)`. Deliberately not readable from `.env`:
    # its environment name is one nobody would write, so an old `QUOTEX_ALLOW_REAL=true` line
    # cannot allow real money.
    quotex_allow_real: bool = Field(default=False, validation_alias="_runtime_quotex_allow_real")
    # TIME = expire at the next clock-aligned expiry, TIMER = a countdown of the given length.
    quotex_time_mode: Literal["TIME", "TIMER"] = "TIME"
    # ON: act on a Deriv result as soon as its exit price is certain, instead of waiting a few
    # seconds for Deriv to mark the contract sold; Deriv's own result still corrects it (D-82).
    deriv_early_result: Literal["ON", "OFF"] = "OFF"

    # Telegram. api_id/api_hash come from https://my.telegram.org (API development tools); the login
    # code and any 2FA password are typed into `npm run telegram:login` and never stored here.
    telegram_api_id: int | None = None
    telegram_api_hash: SecretStr | None = None
    telegram_phone: str | None = None  # international format, +<country code><number>
    # A Telethon string session. The dashboard keeps the login encrypted in the database and fills
    # this in when it builds the engine (decision D-65); it can also be pasted here by hand.
    telegram_session: SecretStr | None = None

    # Deriv (decisions D-74 to D-77). A Personal Access Token per account (demo, and optionally
    # real) with the Trade permission, and the app id registered on Deriv's developer site. The
    # ones stored on the dashboard win (Phase 21); these are read from `.env` until they are moved.
    deriv_app_id: str | None = None
    deriv_token_demo: SecretStr | None = None
    deriv_token_real: SecretStr | None = None
    deriv_api_url: str = "https://api.derivws.com/trading/v1/"
    # Deriv's public socket for past prices (backtests, D-84): no token, no account.
    deriv_public_ws_url: str = "wss://api.derivws.com/trading/v1/options/ws/public"

    @field_validator("telegram_api_id", "telegram_phone", "deriv_app_id", mode="before")
    @classmethod
    def _blank_is_unset(cls, value: object) -> object:
        """A copied `.env` line like `TELEGRAM_API_ID=` means "not set", not an invalid number."""
        return None if isinstance(value, str) and not value.strip() else value

    @field_validator("quotex_host")
    @classmethod
    def _bare_hostname(cls, value: str) -> str:
        return normalise_quotex_host(value)

    @property
    def telegram_session_path(self) -> Path:
        """Telethon appends `.session`; the file holds a login, so it lives in git-ignored data/."""
        return self.data_dir.resolve() / "telegram"

    @property
    def log_path(self) -> Path:
        return self.data_dir.resolve() / "logs" / "engine.log"

    def secret_values(self) -> list[str]:
        """The values that must never appear in a log line."""
        secrets = (
            self.quotex_password,
            self.telegram_api_hash,
            self.secret_key,
            self.telegram_session,
            self.quotex_session,
            self.deriv_token_demo,
            self.deriv_token_real,
        )
        return [s.get_secret_value() for s in secrets if s is not None]

    @property
    def database_path(self) -> Path:
        return self.data_dir.resolve() / "quotex.db"

    @property
    def history_path(self) -> Path:
        """Past prices and backtests (decision D-84): a file of their own, not the trading
        database."""
        return self.data_dir.resolve() / "history.db"

    @property
    def database_url(self) -> str:
        return f"sqlite+aiosqlite:///{self.database_path.as_posix()}"

    @field_validator("public_hosts")
    @classmethod
    def _check_public_hosts(cls, value: str) -> str:
        return ",".join(sorted(parse_public_hosts(value)))

    @field_validator("trusted_proxy")
    @classmethod
    def _check_trusted_proxy(cls, value: str) -> str:
        value = value.strip()
        if not value:
            return ""
        try:
            network = ip_network(value, strict=False)
        except ValueError as exc:
            raise ValueError(
                f"TRUSTED_PROXY must be an IP address or network, not {value!r}"
            ) from exc
        if network.prefixlen == 0:
            raise ValueError("TRUSTED_PROXY must not trust every address")
        return str(network) if network.num_addresses > 1 else str(network.network_address)

    @property
    def public_host_names(self) -> frozenset[str]:
        return parse_public_hosts(self.public_hosts)

    @model_validator(mode="after")
    def _public_hosts_need_the_proxy(self) -> Settings:
        if self.public_hosts and not self.trusted_proxy:
            raise ValueError(
                "PUBLIC_HOSTS needs TRUSTED_PROXY (the proxy's address): without it the login "
                "cookie is not limited to HTTPS and every visitor looks like the proxy."
            )
        return self

    @model_validator(mode="after")
    def _refuse_public_bind(self) -> Settings:
        if not self.allow_public_bind and not self.container and not is_loopback_host(self.host):
            raise PublicBindRefusedError(
                f"Refusing to listen on {self.host!r}: the API can place trades and is meant for "
                "loopback. Use HOST=127.0.0.1, or set ALLOW_PUBLIC_BIND=true if you really mean "
                "it. (Inside the Docker image, CONTAINER=true is set for you.)"
            )
        return self


@lru_cache
def get_settings() -> Settings:
    """Process-wide settings, built once."""
    return Settings()
