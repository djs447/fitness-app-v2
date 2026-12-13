"""Rate limits on failed sign-ins, per account and per IP address (NFR-SEC-003).

Only failures count. Each limit is a fixed 15-minute window that starts at its
first failure. Counts live in the shared cache (Redis), so every server process
sees the same numbers.

The account count is keyed on the normalised identifier the visitor typed,
whether or not an account has it, so being blocked never reveals that an
account exists.
"""

import hashlib
import math
import time

from django.core.cache import cache
from django.http import HttpRequest

WINDOW_SECONDS = 15 * 60
ACCOUNT_LIMIT = 5
IP_LIMIT = 20


def client_ip(request: HttpRequest) -> str:
    """Return the address the request came from, for the per-IP limit.

    Reads REMOTE_ADDR only. X-Forwarded-For is not trusted until the hosting
    decision (OD-002) says which proxy sets it; revisit this then, or every
    visitor behind one proxy will share a single limit.

    Args:
        request: The incoming request.

    Returns:
        The client's IP address, or an empty string if the server gave none.
    """
    return str(request.META.get("REMOTE_ADDR", ""))


def sign_in_retry_after(identifier: str, ip: str) -> int | None:
    """Return how many seconds to wait before signing in again, if blocked.

    Args:
        identifier: The Username or Email the visitor typed.
        ip: The visitor's IP address.

    Returns:
        Seconds until the longest active block ends, or None when sign-in is open.
    """
    waits = [
        wait
        for key, limit in ((_account_key(identifier), ACCOUNT_LIMIT), (_ip_key(ip), IP_LIMIT))
        if (wait := _seconds_blocked(key, limit)) is not None
    ]
    return max(waits) if waits else None


def record_failed_sign_in(identifier: str, ip: str) -> None:
    """Count one failed sign-in against the account and the IP address.

    Args:
        identifier: The Username or Email the visitor typed.
        ip: The visitor's IP address.
    """
    _increment(_account_key(identifier))
    _increment(_ip_key(ip))


def clear_failed_sign_ins(identifier: str) -> None:
    """Forget an account's failures after it signs in. The address keeps its count.

    Args:
        identifier: The Username or Email the User signed in with.
    """
    key = _account_key(identifier)
    cache.delete_many([f"{key}:count", f"{key}:ends"])


def _seconds_blocked(key: str, limit: int) -> int | None:
    values = cache.get_many([f"{key}:count", f"{key}:ends"])
    count, ends = values.get(f"{key}:count", 0), values.get(f"{key}:ends")
    if ends is None or count < limit:
        return None
    remaining = math.ceil(ends - time.time())
    return remaining if remaining > 0 else None


def _increment(key: str) -> None:
    # add() is atomic and only sets a missing key, so the first failure starts the
    # window and concurrent failures agree on it. Both keys expire with the window.
    cache.add(f"{key}:ends", time.time() + WINDOW_SECONDS, timeout=WINDOW_SECONDS)
    cache.add(f"{key}:count", 0, timeout=WINDOW_SECONDS)
    try:
        cache.incr(f"{key}:count")
    except ValueError:
        # The count expired between add() and incr(); start it again.
        cache.add(f"{key}:count", 1, timeout=WINDOW_SECONDS)


def _account_key(identifier: str) -> str:
    normalised = identifier.strip().casefold()
    # Hashed, so the cache never holds the Usernames or Emails people typed.
    digest = hashlib.sha256(normalised.encode()).hexdigest()
    return f"sign-in:account:{digest}"


def _ip_key(ip: str) -> str:
    return f"sign-in:ip:{ip}"
