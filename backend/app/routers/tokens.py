"""Personal access tokens for the MCP service «geo-kurs» (docs/ARCHITECTURE.md §5.6).

A language-model client cannot log in with a password and a cookie: it sends a bearer
token with every request. Participants create one here, while logged in, and paste it
into their client. The MCP service — a separate container with no access to the
application database — asks this router whether a token is good:

  - ``/me/mcp-tokens``     list, create (the token is shown once), revoke
  - ``/mcp/introspect``    for the MCP service only: token → user, or 401

The introspection endpoint is the "service access" the MCP service needed. It answers
only a caller that presents ``MCP_SERVICE_KEY`` (a secret in deploy/.env that only the
API and the MCP container know), so from the outside it is a closed door even though it
sits under the public ``/api`` prefix.

Tokens are stored as SHA-256 (they are 32 random bytes — nothing to brute-force, so no
slow hash is needed), expire after at most ``MAX_DAYS``, are good for MCP only and never
for the API itself, and a participant holds at most ``MAX_ACTIVE`` at a time.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import asyncpg
from fastapi import APIRouter, Depends, Header, HTTPException, Response, status
from pydantic import BaseModel, Field

from app.config import Settings, get_settings
from app.db import app_pool
from app.ratelimit import SlidingWindowLimiter
from app.security import audit, current_user

router = APIRouter(prefix='/api/v1', tags=['mcp'])

TOKEN_PREFIX = 'gk_'
MAX_ACTIVE = 5
MAX_DAYS = 90
DEFAULT_DAYS = 30

_create_limiter = SlidingWindowLimiter(max_events=20, window_seconds=3600)


def new_token() -> str:
    """``gk_`` + 43 URL-safe characters (32 random bytes)."""
    return TOKEN_PREFIX + secrets.token_urlsafe(32)


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode('utf-8')).hexdigest()


def looks_like_token(token: str) -> bool:
    return token.startswith(TOKEN_PREFIX) and 20 <= len(token) <= 100


def service_key_ok(settings: Settings, presented: str | None) -> bool:
    """Constant-time check of the MCP service's key. No key configured: nobody passes."""
    expected = settings.mcp_service_key
    if not expected or not presented:
        return False
    return hmac.compare_digest(expected.encode('utf-8'), presented.encode('utf-8'))


class TokenCreate(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    days: int = Field(default=DEFAULT_DAYS, ge=1, le=MAX_DAYS)


class IntrospectRequest(BaseModel):
    token: str = Field(min_length=1, max_length=200)


def _out(row: asyncpg.Record) -> dict[str, Any]:
    now = datetime.now(timezone.utc)
    return {
        'id': str(row['id']),
        'name': row['name'],
        'prefix': row['prefix'],
        'created_at': row['created_at'].isoformat(),
        'expires_at': row['expires_at'].isoformat(),
        'last_used_at': row['last_used_at'].isoformat() if row['last_used_at'] else None,
        'revoked_at': row['revoked_at'].isoformat() if row['revoked_at'] else None,
        'active': row['revoked_at'] is None and row['expires_at'] > now,
    }


@router.get('/me/mcp-tokens')
async def list_tokens(
    user: asyncpg.Record = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    rows = await app_pool().fetch(
        'SELECT id, name, prefix, created_at, expires_at, last_used_at, revoked_at '
        'FROM api_token WHERE user_id = $1 ORDER BY created_at DESC',
        user['id'],
    )
    return {
        'tokens': [_out(r) for r in rows],
        'mcp_url': settings.mcp_public_url,
        'max_active': MAX_ACTIVE,
        'max_days': MAX_DAYS,
        'enabled': bool(settings.mcp_service_key),
    }


@router.post('/me/mcp-tokens', status_code=status.HTTP_201_CREATED)
async def create_token(
    body: TokenCreate,
    user: asyncpg.Record = Depends(current_user),
) -> dict[str, Any]:
    """Create a token. The response is the only time the token itself is shown."""
    _create_limiter.check(f'mcp-token:{user["id"]}')
    token = new_token()
    expires = datetime.now(timezone.utc) + timedelta(days=body.days)
    pool = app_pool()
    async with pool.acquire() as conn:
        async with conn.transaction():
            # Serialise per user so two parallel requests cannot both pass the cap.
            await conn.execute('SELECT 1 FROM app_user WHERE id = $1 FOR UPDATE', user['id'])
            active = await conn.fetchval(
                'SELECT count(*) FROM api_token WHERE user_id = $1 '
                'AND revoked_at IS NULL AND expires_at > now()',
                user['id'],
            )
            if active >= MAX_ACTIVE:
                raise HTTPException(
                    status.HTTP_409_CONFLICT,
                    f'Sie haben bereits {MAX_ACTIVE} gültige Tokens. Widerrufen Sie zuerst eines.',
                )
            row = await conn.fetchrow(
                'INSERT INTO api_token (user_id, name, prefix, token_hash, expires_at) '
                'VALUES ($1, $2, $3, $4, $5) '
                'RETURNING id, name, prefix, created_at, expires_at, last_used_at, revoked_at',
                user['id'],
                body.name.strip() or 'MCP',
                token[:10],
                token_hash(token),
                expires,
            )
            await audit(conn, str(user['id']), 'mcp_token.create', str(row['id']),
                        {'name': row['name'], 'days': body.days})
    return {**_out(row), 'token': token}


@router.delete('/me/mcp-tokens/{token_id}', status_code=status.HTTP_204_NO_CONTENT)
async def revoke_token(
    token_id: str,
    user: asyncpg.Record = Depends(current_user),
) -> Response:
    try:
        tid = uuid.UUID(token_id)
    except ValueError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Token nicht gefunden')
    pool = app_pool()
    async with pool.acquire() as conn:
        async with conn.transaction():
            done = await conn.fetchval(
                'UPDATE api_token SET revoked_at = now() '
                'WHERE id = $1 AND user_id = $2 AND revoked_at IS NULL RETURNING id',
                tid,
                user['id'],
            )
            if done is None:
                raise HTTPException(status.HTTP_404_NOT_FOUND, 'Token nicht gefunden')
            await audit(conn, str(user['id']), 'mcp_token.revoke', str(tid))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post('/mcp/introspect', include_in_schema=False)
async def introspect(
    body: IntrospectRequest,
    x_service_key: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """For the MCP service only: is this token good, and whose is it?

    No user data beyond the account id and role leaves here — the MCP service logs
    tool calls under the id, never under a name or an address.
    """
    if not settings.mcp_service_key:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, 'MCP is not configured')
    if not service_key_ok(settings, x_service_key):
        raise HTTPException(status.HTTP_403_FORBIDDEN, 'Forbidden')
    if not looks_like_token(body.token):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, 'Invalid token')
    row = await app_pool().fetchrow(
        'SELECT t.id, t.expires_at, u.id AS user_id, u.role '
        'FROM api_token t JOIN app_user u ON u.id = t.user_id '
        "WHERE t.token_hash = $1 AND t.scope = 'mcp' AND t.revoked_at IS NULL "
        'AND t.expires_at > now() AND u.is_active',
        token_hash(body.token),
    )
    if row is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, 'Invalid token')
    # At most one write a minute per token: the list shows "last used", not a log.
    await app_pool().execute(
        'UPDATE api_token SET last_used_at = now() WHERE id = $1 '
        "AND (last_used_at IS NULL OR last_used_at < now() - interval '1 minute')",
        row['id'],
    )
    return {
        'user_id': str(row['user_id']),
        'role': row['role'],
        'token_id': str(row['id']),
        'expires_at': row['expires_at'].isoformat(),
    }
