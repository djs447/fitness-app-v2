"""Tests for the sign-in rate limits: per account and per IP address."""

import time

import pytest

from accounts.sign_in_limits import (
    clear_failed_sign_ins,
    record_failed_sign_in,
    sign_in_retry_after,
)

# NFR-SEC-003

WINDOW_SECONDS = 15 * 60


def fail(identifier: str, ip: str, times: int) -> None:
    """Record `times` failed sign-ins for one identifier from one IP address."""
    for _ in range(times):
        record_failed_sign_in(identifier, ip)


def test_four_failed_attempts_leave_the_account_open() -> None:
    """Fewer than five failures do not block the account."""
    fail("sam", "10.0.0.1", 4)

    assert sign_in_retry_after("sam", "10.0.0.2") is None


def test_five_failed_attempts_block_the_account_from_any_address() -> None:
    """The fifth failure blocks the account, whichever IP address tries next."""
    fail("sam", "10.0.0.1", 5)

    retry_after = sign_in_retry_after("sam", "10.0.0.2")

    assert retry_after is not None
    assert 0 < retry_after <= WINDOW_SECONDS


def test_account_limit_ignores_case_and_surrounding_spaces() -> None:
    """Changing the identifier's case does not buy more attempts."""
    fail("Sam@Example.com", "10.0.0.1", 3)
    fail("  sam@example.COM ", "10.0.0.1", 2)

    assert sign_in_retry_after("sam@example.com", "10.0.0.9") is not None


def test_blocked_account_does_not_block_other_accounts() -> None:
    """One account's failures leave other accounts alone."""
    fail("sam", "10.0.0.1", 5)

    assert sign_in_retry_after("alex", "10.0.0.2") is None


def test_twenty_failed_attempts_block_the_address_for_every_account() -> None:
    """Spreading failures across accounts still trips the per-IP limit."""
    for n in range(20):
        record_failed_sign_in(f"user{n}", "10.0.0.1")

    assert sign_in_retry_after("someone-new", "10.0.0.1") is not None
    assert sign_in_retry_after("someone-new", "10.0.0.2") is None


def test_nineteen_failed_attempts_leave_the_address_open() -> None:
    """Fewer than twenty failures from one address do not block it."""
    for n in range(19):
        record_failed_sign_in(f"user{n}", "10.0.0.1")

    assert sign_in_retry_after("someone-new", "10.0.0.1") is None


def test_block_lifts_when_the_window_ends(monkeypatch: pytest.MonkeyPatch) -> None:
    """A blocked account can try again once 15 minutes have passed."""
    fail("sam", "10.0.0.1", 5)
    started = time.time()

    # Moves the clock for the limits and for the cache's own expiry alike.
    monkeypatch.setattr(time, "time", lambda: started + WINDOW_SECONDS + 1)

    assert sign_in_retry_after("sam", "10.0.0.1") is None


def test_clearing_an_account_resets_only_its_own_count() -> None:
    """A successful sign-in clears the account's failures but not the address's."""
    for n in range(15):
        record_failed_sign_in(f"user{n}", "10.0.0.1")
    fail("sam", "10.0.0.1", 4)

    clear_failed_sign_ins("sam")
    fail("sam", "10.0.0.1", 1)

    # The account count restarted at 1 of 5; the address is now at 20 of 20.
    assert sign_in_retry_after("sam", "10.0.0.2") is None
    assert sign_in_retry_after("sam", "10.0.0.1") is not None
