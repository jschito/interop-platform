import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, TypeVar

import anyio.to_thread
import asyncpg
import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from cryptography.fernet import Fernet
from fastapi import Depends, HTTPException, Request, status

from app.config import Settings, get_settings
from app.db import app_pool

_hasher = PasswordHasher()

# A precomputed hash to verify against when the email is unknown. Without it the
# login handler skips argon2 entirely on a miss, and the timing difference is a
# reliable oracle for whether an address is registered. Verifying this dummy on
# the miss path makes both branches do the same work.
_DUMMY_HASH = _hasher.hash('interop-timing-equaliser')

JWT_ALGORITHM = 'HS256'
SESSION_COOKIE = 'interop_session'


T = TypeVar('T')
# Each argon2 run takes 64 MiB. A class that signs in at the same moment must not take the
# container's whole memory, so they run two at a time and the others wait a second.
PASSWORD_RUNS = 2
_password_turns: anyio.CapacityLimiter | None = None


async def password_work(work: Callable[..., T], *args: Any) -> T:
    """Hash or verify off the event loop, in turn."""
    global _password_turns
    if _password_turns is None:
        _password_turns = anyio.CapacityLimiter(PASSWORD_RUNS)
    return await anyio.to_thread.run_sync(work, *args, limiter=_password_turns)


def dummy_verify() -> None:
    """Spend the same time as a real password check, then discard the result."""
    verify_password(_DUMMY_HASH, 'interop-timing-equaliser-wrong')

# The alphabet for generated database passwords. Deliberately excludes characters
# that break libpq connection strings or get mangled when a participant copies the
# password out of a PDF: quotes, backslash, space, and the visually ambiguous ones.
_PW_ALPHABET = 'abcdefghijkmnopqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789-_'


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(hashed: str, password: str) -> bool:
    try:
        _hasher.verify(hashed, password)
        return True
    except (VerifyMismatchError, ValueError):
        return False


def generate_db_password(length: int = 20) -> str:
    return ''.join(secrets.choice(_PW_ALPHABET) for _ in range(length))


def encrypt_secret(settings: Settings, value: str) -> str:
    return Fernet(settings.encryption_key.encode()).encrypt(value.encode()).decode()


def decrypt_secret(settings: Settings, token: str) -> str:
    return Fernet(settings.encryption_key.encode()).decrypt(token.encode()).decode()


def hash_ip(settings: Settings, ip: str | None) -> str | None:
    """Salted hash of a client address for the consent log.

    Storing the address itself would make the consent record — whose only purpose is
    proving that consent was given — into a tracking log of its own.
    """
    if not ip:
        return None
    return hashlib.sha256(f'{settings.ip_hash_salt}:{ip}'.encode()).hexdigest()


def issue_token(settings: Settings, user_id: str, role: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        'sub': user_id,
        'role': role,
        'iat': now,
        'exp': now + timedelta(hours=settings.session_hours),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=JWT_ALGORITHM)


def _decode(settings: Settings, token: str) -> dict[str, Any]:
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, 'Session expired')
    except jwt.InvalidTokenError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, 'Invalid session')


async def current_user(
    request: Request,
    settings: Settings = Depends(get_settings),
) -> asyncpg.Record:
    """Resolve the session from the cookie, falling back to a bearer header.

    The cookie is the browser path (HttpOnly, so XSS cannot read it); the header
    exists for scripted access from the course exercises.
    """
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        auth = request.headers.get('authorization', '')
        if auth.startswith('Bearer '):
            token = auth.removeprefix('Bearer ').strip()
    if not token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, 'Not authenticated')

    payload = _decode(settings, token)
    row = await app_pool().fetchrow(
        'SELECT id, email, display_name, role, is_active, sessions_valid_from, terms_version '
        'FROM app_user WHERE id = $1',
        payload['sub'],
    )
    if row is None or not row['is_active']:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, 'Account disabled or removed')
    # A token issued before the account's cut-off has been revoked — by a password
    # change, which moves the cut-off to now(). One second of leeway absorbs the
    # rounding between the JWT's integer `iat` and the stored timestamp.
    issued_at = payload.get('iat', 0)
    if issued_at + 1 < row['sessions_valid_from'].timestamp():
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, 'Session expired')
    return row


def terms_accepted(stored_version: str | None, settings: Settings) -> bool:
    """Has an account accepted the terms of use in the version that applies now?

    Only an exact match counts. An account that never accepted (NULL) and one that
    accepted an earlier version are treated alike: both are asked again.

    Terms of use are the operator's. An instance whose operator is not configured
    (a development copy) has none, so there is nothing to accept and nobody is asked.
    Nor does anybody agree on terms with themselves: the local mode has none either.
    """
    if settings.is_local or not settings.operator_configured:
        return True
    return bool(stored_version) and stored_version == settings.terms_version


def require_role(*roles: str):
    """Dependency factory: allow only the given application roles."""

    async def _guard(user: asyncpg.Record = Depends(current_user)) -> asyncpg.Record:
        if user['role'] not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, 'Insufficient permissions')
        return user

    return _guard


require_admin = require_role('admin')
require_staff = require_role('admin', 'instructor')


async def audit(
    conn: asyncpg.Connection,
    actor_id: str | None,
    action: str,
    target: str = '',
    detail: dict | None = None,
) -> None:
    import json

    await conn.execute(
        'INSERT INTO audit_log (actor_id, action, target, detail) VALUES ($1, $2, $3, $4)',
        actor_id,
        action,
        target,
        json.dumps(detail or {}),
    )
