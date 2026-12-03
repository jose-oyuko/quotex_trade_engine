"""Password hashing and the login throttle, with the real (full-cost) settings."""

from __future__ import annotations

import time

import pytest

from app.auth import passwords
from app.auth.passwords import hash_password, password_problem, verify_password


def test_a_password_verifies_against_its_own_hash_only() -> None:
    stored = hash_password("correct horse battery")
    assert verify_password("correct horse battery", stored)
    assert not verify_password("correct horse batter", stored)
    assert not verify_password("", stored)


def test_the_hash_does_not_contain_the_password_and_differs_every_time() -> None:
    first, second = hash_password("correct horse battery"), hash_password("correct horse battery")
    assert "correct horse" not in first
    assert first != second  # a fresh random salt each time
    assert first.startswith(f"scrypt${passwords.N}${passwords.R}${passwords.P}$")


@pytest.mark.parametrize(
    "stored",
    [
        "",
        "plain-text",
        "scrypt$1$2$3$4",
        "bcrypt$1$2$3$4$5",
        "scrypt$x$8$3$AAAA$AAAA",
        "scrypt$$$$$",
    ],
)
def test_a_malformed_hash_never_matches_and_never_raises(stored: str) -> None:
    assert verify_password("anything at all", stored) is False


def test_an_old_hash_still_verifies_after_the_cost_is_raised(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The cost is stored in the hash, so raising the constants later does not lock anyone out."""
    monkeypatch.setattr(passwords, "N", 2**4)
    stored = hash_password("correct horse battery")
    monkeypatch.setattr(passwords, "N", 2**14)
    assert verify_password("correct horse battery", stored)


def test_hashing_is_slow_enough_to_matter_and_not_slower_than_a_second() -> None:
    started = time.perf_counter()
    hash_password("correct horse battery")
    elapsed = time.perf_counter() - started
    assert 0.005 < elapsed < 2.0, elapsed  # a guard against an accidental cost of 1 or of 2**25


@pytest.mark.parametrize(
    ("password", "fragment"),
    [
        ("", "empty"),
        ("          ", "only spaces"),
        ("x" * 257, "at most 256"),
    ],
)
def test_unacceptable_passwords_say_why(password: str, fragment: str) -> None:
    problem = password_problem(password)
    assert problem is not None and fragment in problem


@pytest.mark.parametrize("password", ["a", "1234", "short", "owner", "x" * 256])
def test_whatever_the_person_chooses_is_fine_however_short_or_plain(password: str) -> None:
    """Decision D-89: they know the risk; five wrong tries lock the login."""
    assert password_problem(password) is None
