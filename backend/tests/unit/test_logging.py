"""Logging: a rotating JSON file, and no secret in any line."""

from __future__ import annotations

import json
import logging
import subprocess
import sys
from pathlib import Path

import pytest
import structlog

from app.core.config import Settings
from app.core.logging import REDACTED, configure_logging, forget_secret, redactor, register_secret


@pytest.fixture(autouse=True)
def restore_logging():  # type: ignore[no-untyped-def]
    """Leave the process the way the test suite expects it (no file handlers, no open files)."""
    yield
    root = logging.getLogger()
    for handler in root.handlers:
        handler.close()
    root.handlers[:] = []
    structlog.configure(  # back to what tests/conftest.py sets up for the rest of the suite
        processors=[
            structlog.dev.ConsoleRenderer(
                colors=False, exception_formatter=structlog.dev.plain_traceback
            )
        ]
    )


def lines(path: Path) -> list[dict[str, object]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_log_lines_go_to_a_json_file_a_tool_can_read(tmp_path: Path) -> None:
    file = tmp_path / "logs" / "engine.log"  # the folder does not exist yet
    configure_logging("INFO", json_output=False, log_file=file)
    structlog.get_logger().info("trade_placed", asset="EURUSD", step=2)
    logging.getLogger("uvicorn.error").warning("from a library")
    first, second = lines(file)
    assert first["event"] == "trade_placed" and first["asset"] == "EURUSD" and first["step"] == 2
    assert first["level"] == "info" and str(first["timestamp"]).endswith("Z")
    assert second["event"] == "from a library" and second["level"] == "warning"


def test_the_file_is_rotated_by_size_and_old_files_are_pruned(tmp_path: Path) -> None:
    file = tmp_path / "engine.log"
    configure_logging("INFO", json_output=True, log_file=file, max_bytes=1_500, backups=2)
    log = structlog.get_logger()
    for n in range(300):
        log.info("something_happened", number=n, padding="x" * 40)
    names = sorted(p.name for p in tmp_path.iterdir())
    assert names == ["engine.log", "engine.log.1", "engine.log.2"]  # at most two old files kept
    assert all(p.stat().st_size <= 1_500 + 300 for p in tmp_path.iterdir())  # about max_bytes each
    newest = [int(str(entry["number"])) for entry in lines(file)]
    older = [int(str(entry["number"])) for entry in lines(tmp_path / "engine.log.1")]
    assert newest[-1] == 299 and max(older) < min(newest)  # newest in the live file, in order


def test_without_a_file_nothing_is_written_to_disk(tmp_path: Path) -> None:
    configure_logging("INFO", json_output=False, log_file=None)
    structlog.get_logger().info("hello")
    assert list(tmp_path.iterdir()) == []


def test_reconfiguring_does_not_keep_the_old_file_open(tmp_path: Path) -> None:
    first = tmp_path / "a.log"
    configure_logging("INFO", json_output=False, log_file=first)
    configure_logging("INFO", json_output=False, log_file=tmp_path / "b.log")
    first.unlink()  # impossible on Windows while a handle is open
    assert not first.exists()


SECRET = "p4ssw0rd-do-not-print"
HASH = "0123456789abcdef0123456789abcdef"


def test_secrets_are_replaced_in_messages_fields_and_nested_values(tmp_path: Path) -> None:
    file = tmp_path / "engine.log"
    configure_logging("INFO", json_output=False, log_file=file, secrets=[SECRET, HASH])
    log = structlog.get_logger()
    log.info(f"login failed for password {SECRET}")
    log.info("connecting", url=f"wss://user:{SECRET}@host/ws", nested={"a": [HASH, "fine"]})
    text = file.read_text(encoding="utf-8")
    assert SECRET not in text and HASH not in text
    first, second = lines(file)
    assert first["event"] == f"login failed for password {REDACTED}"
    assert second["url"] == f"wss://user:{REDACTED}@host/ws"
    assert second["nested"] == {"a": [REDACTED, "fine"]}


def test_secrets_are_replaced_in_exception_text_and_in_library_logs(tmp_path: Path) -> None:
    file = tmp_path / "engine.log"
    configure_logging("INFO", json_output=False, log_file=file, secrets=[SECRET])
    try:
        raise RuntimeError(f"bad credentials: {SECRET}")
    except RuntimeError:
        structlog.get_logger().error("login_failed", exc_info=True)
    logging.getLogger("some.library").error("handshake with %s failed", SECRET)
    text = file.read_text(encoding="utf-8")
    assert SECRET not in text
    entries = lines(file)
    assert "bad credentials" in str(entries[0]["exception"]) and REDACTED in str(
        entries[0]["exception"]
    )
    assert entries[1]["event"] == f"handshake with {REDACTED} failed"


def test_short_values_are_not_treated_as_secrets() -> None:
    process = redactor(["abc", "", "x"])  # a 3-letter "secret" would blank out ordinary words
    assert process(None, "info", {"event": "abc x"}) == {"event": "abc x"}


def test_the_settings_know_which_values_are_secret() -> None:
    settings = Settings(  # type: ignore[call-arg]
        _env_file=None,
        quotex_password=SECRET,
        telegram_api_hash=HASH,
        quotex_email="me@example.com",
    )
    assert sorted(settings.secret_values()) == sorted([SECRET, HASH])  # the email is not a secret
    assert SECRET not in repr(settings) and HASH not in repr(settings)
    assert Settings(_env_file=None).secret_values() == []  # type: ignore[call-arg]


def test_the_log_file_lives_in_the_data_folder_by_default(tmp_path: Path) -> None:
    settings = Settings(_env_file=None, data_dir=tmp_path)  # type: ignore[call-arg]
    assert settings.log_path == tmp_path.resolve() / "logs" / "engine.log"
    assert (settings.log_to_file, settings.log_max_mb, settings.log_backups) == (True, 10, 5)


def test_a_secret_learned_while_running_is_hidden_in_every_line_until_forgotten(
    tmp_path: Path,
) -> None:
    """The Telegram bot's token is typed on the Settings page after logging was set up, and it is
    part of every address the bot calls (Phase 37)."""
    file = tmp_path / "engine.log"
    token = "123456789:AAH-a_token_typed_after_start_0123456789"
    configure_logging("INFO", json_output=False, log_file=file)
    register_secret(token)
    try:
        structlog.get_logger().info("calling", address=f"https://api.telegram.org/bot{token}/getMe")
        logging.getLogger("some.library").warning("GET https://api.telegram.org/bot%s/getMe", token)
    finally:
        forget_secret(token)
    structlog.get_logger().info("after", address=f"/bot{token}/getMe")
    for handler in logging.getLogger().handlers:
        handler.flush()
    written = file.read_text(encoding="utf-8")
    hidden, shown = written.splitlines()[:2], written.splitlines()[2]
    assert all(token not in line and REDACTED in line for line in hidden)
    assert token in shown  # forgotten secrets are not hidden any more


# What the application does, in a process of its own (pyquotex changes the logging only when it is
# first imported): log in at DEBUG, load Quotex, then open a socket the way the Deriv code does.
ONE_TIME_CODE = "otp-that-must-never-be-written"
SOCKET_SCRIPT = """
import asyncio, logging, sys
from pathlib import Path

from websockets.asyncio.client import connect
from websockets.asyncio.server import serve

from app.core.logging import configure_logging

def log_in() -> None:
    configure_logging("DEBUG", json_output=True, log_file=Path(sys.argv[1]))

def load_quotex() -> None:
    import app.quotex.pyquotex_client

for step in ([log_in, load_quotex] if sys.argv[2] == "logging first" else [load_quotex, log_in]):
    step()

async def main() -> None:
    async def echo(ws):
        async for frame in ws:
            await ws.send(frame)

    async with serve(echo, "127.0.0.1", 0) as server:
        port = server.sockets[0].getsockname()[1]
        async with connect(f"ws://127.0.0.1:{port}/ws/demo?otp=" + sys.argv[3]) as ws:
            await ws.send("a frame")
            await ws.recv()
    logging.getLogger("websockets.client").warning("a real problem is still written")

asyncio.run(main())
"""


@pytest.mark.parametrize("order", ["logging first", "quotex first"])
def test_socket_traffic_and_derivs_one_time_code_are_never_logged(
    tmp_path: Path, order: str
) -> None:
    file = tmp_path / "engine.log"
    run = subprocess.run(  # noqa: S603 - this Python, running the script above
        [sys.executable, "-c", SOCKET_SCRIPT, str(file), order, ONE_TIME_CODE],
        cwd=Path(__file__).parents[2],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert run.returncode == 0, run.stderr
    written = file.read_text(encoding="utf-8")
    for output in (written, run.stderr):  # the file and the console (Docker's log)
        assert ONE_TIME_CODE not in output
        assert "a frame" not in output
        assert "a real problem is still written" in output


def test_httpx_does_not_log_the_address_of_every_call(tmp_path: Path) -> None:
    """httpx logs each request's address at INFO, and the bot's address holds its token."""
    configure_logging("DEBUG", json_output=False, log_file=tmp_path / "engine.log")
    assert logging.getLogger("httpx").getEffectiveLevel() >= logging.WARNING
    assert logging.getLogger("httpcore").getEffectiveLevel() >= logging.WARNING
