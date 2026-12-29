"""A small in-process rate limiter for the abuse-sensitive endpoints.

Login, registration and seat claim verify a secret (a password, an enrollment
key) and are the natural targets of a guessing loop. There is a single API
process, so a plain in-memory sliding window is enough and needs no Redis; if
the API is ever scaled out, this moves to a Traefik middleware instead.

A class sits behind one address: the router of the course room. So a sign-in or a
registration that succeeds costs nothing, and only failures count — few per
account, more per address, because thirty people mistype more often than one.

Keyed by client IP *and* route, so a burst of failed logins cannot also lock a
person out of registering, and one noisy address cannot exhaust another's
budget. The window is fixed-size and swept lazily, so memory is bounded by the
number of distinct addresses seen in one window.
"""

from __future__ import annotations

import time
from collections import defaultdict
from collections.abc import Iterator
from contextlib import contextmanager

from fastapi import HTTPException, Request, status


class SlidingWindowLimiter:
    def __init__(self, max_events: int, window_seconds: float) -> None:
        self.max_events = max_events
        self.window = window_seconds
        self._hits: dict[str, list[float]] = defaultdict(list)

    def check(self, key: str) -> None:
        now = time.monotonic()
        cutoff = now - self.window
        hits = [t for t in self._hits[key] if t > cutoff]
        if len(hits) >= self.max_events:
            retry = int(hits[0] + self.window - now) + 1
            self._hits[key] = hits
            raise HTTPException(
                status.HTTP_429_TOO_MANY_REQUESTS,
                'Zu viele Versuche. Bitte warten Sie einen Moment.',
                headers={'Retry-After': str(max(1, retry))},
            )
        hits.append(now)
        self._hits[key] = hits
        # Opportunistic sweep so an address that never returns is not kept forever.
        if len(self._hits) > 4096:
            for k in [k for k, v in self._hits.items() if not v or v[-1] < cutoff]:
                self._hits.pop(k, None)

    @contextmanager
    def failures(self, key: str) -> Iterator[None]:
        """Count what happens inside only if it fails.

        The attempt is counted before it starts and forgiven when it succeeds, so guesses
        sent at the same moment cannot slip past the limit together.
        """
        self.check(key)
        mine = self._hits[key][-1]
        yield
        if mine in self._hits.get(key, ()):
            self._hits[key].remove(mine)


def client_ip(request: Request) -> str:
    # uvicorn runs with --proxy-headers and FORWARDED_ALLOW_IPS (Dockerfile), so
    # request.client is already the real client as the reverse proxy reported it.
    if request.client and request.client.host:
        return request.client.host
    forwarded = request.headers.get('x-forwarded-for', '')
    return forwarded.split(',')[0].strip() or 'unknown'


def rate_limit(limiter: SlidingWindowLimiter, name: str):
    """FastAPI dependency: reject the caller's IP once it exceeds the window."""

    async def _dep(request: Request) -> None:
        limiter.check(f'{name}:{client_ip(request)}')

    return _dep


# Credential-guessing surfaces, failures only: generous enough not to catch a student who
# mistypes a few times, tight enough to make scripted enumeration pointless.
account_limiter = SlidingWindowLimiter(max_events=10, window_seconds=300)
address_limiter = SlidingWindowLimiter(max_events=60, window_seconds=300)
# Anonymous writes (consent) — stop a loop from filling the table, nothing more.
consent_limiter = SlidingWindowLimiter(max_events=300, window_seconds=3600)
