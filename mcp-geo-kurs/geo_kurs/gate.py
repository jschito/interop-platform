"""The door of «geo-kurs»: a bearer token per participant, checked by the API.

Every request to /mcp must carry ``Authorization: Bearer gk_…``. The token belongs
to a platform account; participants create it on the page "MCP-Zugang". This
container has no access to the application database, so it asks the API
(``POST /api/v1/mcp/introspect``, with the service key only it and the API know).
Answers are cached for a minute; a revoked token stops working within that minute.

Per participant: at most REQUESTS_PER_HOUR HTTP requests (a tool call is one; a
client's "list tools" another), so one looping model cannot occupy the service
for everybody else — course module 5, "Limiten gehören in den Server".
"""

from __future__ import annotations

import contextvars
import hashlib
import json
import logging
import time
from collections import defaultdict
from typing import NamedTuple

import httpx

log = logging.getLogger('geo_kurs.gate')

REQUESTS_PER_HOUR = 600
_POSITIVE_TTL = 60.0
_NEGATIVE_TTL = 15.0


class Principal(NamedTuple):
    user_id: str
    role: str
    token_id: str


CURRENT: contextvars.ContextVar[Principal | None] = contextvars.ContextVar('geo_kurs_principal', default=None)


class GateUnavailable(RuntimeError):
    """The API could not be asked; the request is refused with 503, not 401."""


def _key(token: str) -> str:
    return hashlib.sha256(token.encode('utf-8')).hexdigest()


class TokenGate:
    def __init__(self, app, *, api_url: str, service_key: str, token_page: str) -> None:
        self.app = app
        self.api_url = api_url.rstrip('/')
        self.service_key = service_key
        self.token_page = token_page
        self._cache: dict[str, tuple[float, Principal | None]] = {}
        self._hits: dict[str, list[float]] = defaultdict(list)

    # ------------------------------------------------------------ verification
    def cached(self, token: str) -> Principal | None:
        entry = self._cache.get(_key(token))
        if entry and entry[0] > time.monotonic():
            return entry[1]
        return None

    async def verify(self, token: str) -> Principal | None:
        key = _key(token)
        entry = self._cache.get(key)
        now = time.monotonic()
        if entry and entry[0] > now:
            return entry[1]
        if not token.startswith('gk_') or len(token) > 100:
            principal = None
        else:
            try:
                async with httpx.AsyncClient(timeout=10.0) as client:
                    resp = await client.post(
                        f'{self.api_url}/api/v1/mcp/introspect',
                        json={'token': token},
                        headers={'X-Service-Key': self.service_key},
                    )
            except httpx.HTTPError as exc:
                raise GateUnavailable(str(exc)) from exc
            if resp.status_code == 200:
                data = resp.json()
                principal = Principal(data['user_id'], data['role'], data['token_id'])
            elif resp.status_code == 401:
                principal = None
            else:
                raise GateUnavailable(f'introspection answered {resp.status_code}')
        ttl = _POSITIVE_TTL if principal else _NEGATIVE_TTL
        if len(self._cache) > 2000:
            self._cache = {k: v for k, v in self._cache.items() if v[0] > now}
        self._cache[key] = (now + ttl, principal)
        return principal

    def allow(self, user_id: str) -> int:
        """0 when the request may pass, else the seconds until it may."""
        now = time.monotonic()
        hits = [t for t in self._hits[user_id] if t > now - 3600]
        if len(hits) >= REQUESTS_PER_HOUR:
            self._hits[user_id] = hits
            return int(hits[0] + 3600 - now) + 1
        hits.append(now)
        self._hits[user_id] = hits
        return 0

    # ------------------------------------------------------------------- ASGI
    async def __call__(self, scope, receive, send) -> None:
        if scope['type'] == 'lifespan':
            await self.app(scope, receive, send)
            return
        if scope['type'] != 'http':
            return
        path = scope.get('path', '')
        if path == '/healthz':
            await _reply(send, 200, {'status': 'ok'})
            return
        if path.rstrip('/') != '/mcp':
            await _reply(send, 404, {'error': 'Nicht gefunden. Der MCP-Endpunkt ist /mcp.'})
            return
        token = _bearer(scope)
        if not token:
            await self._unauthorized(send, 'Kein Token. Senden Sie «Authorization: Bearer gk_…».')
            return
        try:
            principal = await self.verify(token)
        except GateUnavailable as exc:
            log.warning('token check failed: %s', exc)
            await _reply(send, 503, {'error': 'Die Anmeldung kann gerade nicht geprüft werden. Bitte später erneut.'})
            return
        if principal is None:
            await self._unauthorized(send, 'Token ungültig, abgelaufen oder widerrufen.')
            return
        wait = self.allow(principal.user_id)
        if wait:
            await _reply(send, 429, {'error': f'Zu viele Anfragen ({REQUESTS_PER_HOUR} pro Stunde). '
                                              f'Wieder möglich in {wait} s.'},
                         extra=[(b'retry-after', str(wait).encode())])
            return
        CURRENT.set(principal)
        scope.setdefault('state', {})['geo_kurs_principal'] = principal
        await self.app(scope, receive, send)

    async def _unauthorized(self, send, message: str) -> None:
        await _reply(send, 401, {'error': message, 'token_erstellen': self.token_page},
                     extra=[(b'www-authenticate', b'Bearer realm="geo-kurs"')])


def _bearer(scope) -> str | None:
    for name, value in scope.get('headers', []):
        if name == b'authorization':
            text = value.decode('latin-1').strip()
            if text[:7].lower() == 'bearer ':
                return text[7:].strip() or None
    return None


async def _reply(send, status: int, body: dict, extra: list[tuple[bytes, bytes]] | None = None) -> None:
    payload = json.dumps(body, ensure_ascii=False).encode('utf-8')
    headers = [(b'content-type', b'application/json; charset=utf-8'),
               (b'content-length', str(len(payload)).encode()), *(extra or [])]
    await send({'type': 'http.response.start', 'status': status, 'headers': headers})
    await send({'type': 'http.response.body', 'body': payload})
