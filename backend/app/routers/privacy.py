"""DSGVO / DSG endpoints: consent record, data export, account deletion.

Design rule: the site must be fully usable when everything except 'necessary' is
declined. There are no third-party requests, no analytics and no external fonts, so
declining costs the visitor nothing — which is what makes the banner honest.
"""

import json
from typing import Any

import asyncpg
from fastapi import APIRouter, Depends, Request, status

from app.config import Settings, get_settings
from app.db import app_pool, course_pool
from app.ratelimit import consent_limiter, rate_limit
from app.schemas import ConsentRequest
from app.security import audit, current_user, hash_ip
from app.services import provisioning

router = APIRouter(prefix='/api/v1', tags=['privacy'])

# Rendered by the banner. 'necessary' is not switchable: without the session cookie
# there is no login, and it is exempt from consent as a strictly necessary cookie.
COOKIE_CATEGORIES = [
    {
        'key': 'necessary',
        'required': True,
        'label_de': 'Notwendig',
        'label_en': 'Strictly necessary',
        'description_de': (
            'Sitzungs-Cookie für die Anmeldung und den CSRF-Schutz. Ohne dieses '
            'Cookie ist keine Anmeldung möglich. Es wird kein Tracking betrieben.'
        ),
        'description_en': (
            'Session cookie for login and CSRF protection. Without it you cannot '
            'sign in. It is not used for tracking.'
        ),
    },
    {
        'key': 'preferences',
        'required': False,
        'label_de': 'Einstellungen',
        'label_en': 'Preferences',
        'description_de': (
            'Speichert lokal Sprache, Farbschema und die zuletzt geöffnete Ansicht. '
            'Verlässt Ihren Browser nicht.'
        ),
        'description_en': (
            'Stores language, colour scheme and the last opened view locally. '
            'Never leaves your browser.'
        ),
    },
]


@router.get('/legal/cookie-categories')
async def cookie_categories(settings: Settings = Depends(get_settings)) -> dict[str, Any]:
    return {
        'policy_version': settings.privacy_policy_version,
        'categories': COOKIE_CATEGORIES,
    }


@router.get('/legal/operator')
async def operator(settings: Settings = Depends(get_settings)) -> dict[str, Any]:
    """Who runs this instance — what the imprint, the privacy policy and the terms
    of use are written around. Public: the pages are readable without an account.

    `operator` is null while nobody has configured one; the pages then show a notice
    instead of a text, and `terms_required` is false.
    """
    return {
        'operator': settings.operator,
        'terms_required': settings.operator_configured,
        'terms_version': settings.terms_version,
    }


@router.post('/legal/consent', status_code=status.HTTP_201_CREATED)
async def record_consent(
    body: ConsentRequest,
    request: Request,
    settings: Settings = Depends(get_settings),
    _: None = Depends(rate_limit(consent_limiter, 'consent')),
) -> dict[str, str]:
    """Store what was agreed to, so Art. 7(1) DSGVO can actually be demonstrated.

    Works for anonymous visitors too: they send a random client-side id. The address
    is only ever stored as a salted hash.
    """
    user_id = None
    try:
        user = await current_user(request, settings)
        user_id = user['id']
    except Exception:
        pass  # not logged in — an anonymous consent record is still valid

    # uvicorn runs with --proxy-headers, so request.client is already the client
    # address Traefik reported. Reading the raw X-Forwarded-For header instead
    # would let a caller spoof it and poison the salted hash in the consent log.
    client_ip = request.client.host if request.client else None

    categories = {**{c['key']: False for c in COOKIE_CATEGORIES}, **body.categories}
    categories['necessary'] = True

    async with app_pool().acquire() as conn:
        row = await conn.fetchrow(
            'INSERT INTO consent (user_id, anon_id, categories, policy_version, ip_hash, '
            ' user_agent) VALUES ($1,$2,$3,$4,$5,$6) RETURNING id',
            user_id,
            body.anon_id,
            json.dumps(categories),
            settings.privacy_policy_version,
            hash_ip(settings, client_ip),
            request.headers.get('user-agent', '')[:500],
        )
    return {'id': str(row['id']), 'policy_version': settings.privacy_policy_version}


@router.get('/me/export')
async def export_my_data(
    user: asyncpg.Record = Depends(current_user),
) -> dict[str, Any]:
    """DSGVO Art. 15/20 — everything stored about the caller, as JSON.

    Seat passwords are deliberately omitted; they are available on the seat page and
    do not belong in a file that gets forwarded by mail.
    """
    pool = app_pool()
    account = await pool.fetchrow(
        'SELECT id, email, display_name, role, is_active, created_at, last_login_at, '
        'terms_version, terms_accepted_at '
        'FROM app_user WHERE id = $1',
        user['id'],
    )
    seats = await pool.fetch(
        'SELECT s.seat_no, s.db_role, s.claimed_at, c.code, c.title '
        'FROM seat s JOIN course c ON c.id = s.course_id WHERE s.claimed_by = $1',
        user['id'],
    )
    jobs = await pool.fetch(
        'SELECT id, kind, status, params, created_at, finished_at FROM job WHERE user_id = $1',
        user['id'],
    )
    uploads = await pool.fetch(
        'SELECT id, original_name, size_bytes, created_at FROM upload WHERE user_id = $1',
        user['id'],
    )
    consents = await pool.fetch(
        'SELECT categories, policy_version, created_at FROM consent WHERE user_id = $1',
        user['id'],
    )
    # The token itself is never stored; its name and dates are.
    mcp_tokens = await pool.fetch(
        'SELECT name, prefix, created_at, expires_at, last_used_at, revoked_at '
        'FROM api_token WHERE user_id = $1',
        user['id'],
    )

    def rows(records) -> list[dict]:
        return [{k: _plain(v) for k, v in r.items()} for r in records]

    return {
        'account': {k: _plain(v) for k, v in account.items()},
        'seats': rows(seats),
        'jobs': rows(jobs),
        'uploads': rows(uploads),
        'consents': rows(consents),
        'mcp_tokens': rows(mcp_tokens),
    }


@router.delete('/me', status_code=status.HTTP_204_NO_CONTENT)
async def delete_my_account(
    user: asyncpg.Record = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> None:
    """DSGVO Art. 17 — delete the account, its uploads, jobs and database role.

    The seat is released rather than destroyed, so the instructor keeps a usable
    course. The role's password is rotated first, so the old credentials stop working
    immediately even before the seat is handed to someone else.
    """
    import shutil
    from pathlib import Path

    pool = app_pool()
    seats = await pool.fetch(
        'SELECT s.*, c.code, c.seat_pad, c.schema_suffixes, c.ends_on, c.grace_days '
        'FROM seat s JOIN course c ON c.id = s.course_id WHERE s.claimed_by = $1',
        user['id'],
    )

    from app.security import encrypt_secret, generate_db_password

    async with course_pool().acquire() as cconn:
        for seat in seats:
            await provisioning.terminate_seat_connections(cconn, seat['db_role'])
            new_password = generate_db_password()
            await provisioning.create_seat(
                cconn, seat['code'], seat['seat_no'], seat['seat_pad'],
                list(seat['schema_suffixes']), new_password,
                provisioning.default_valid_until(seat['ends_on'], seat['grace_days']),
            )
            await pool.execute(
                'UPDATE seat SET db_password_enc = $2, claimed_by = NULL, claimed_at = NULL '
                'WHERE id = $1',
                seat['id'], encrypt_secret(settings, new_password),
            )

    for row in await pool.fetch('SELECT stored_path FROM upload WHERE user_id = $1', user['id']):
        Path(row['stored_path']).unlink(missing_ok=True)
    for row in await pool.fetch(
        'SELECT output_path FROM job WHERE user_id = $1 AND output_path IS NOT NULL', user['id']
    ):
        parent = Path(row['output_path']).parent
        if parent.is_dir() and parent.parent.name == 'outputs':
            shutil.rmtree(parent, ignore_errors=True)

    async with pool.acquire() as conn:
        # Logged before the row disappears; the audit entry keeps the address only as
        # the record of the deletion request itself.
        await audit(conn, None, 'user.self_delete', user['email'])
        await conn.execute('DELETE FROM app_user WHERE id = $1', user['id'])


def _plain(value: Any) -> Any:
    import datetime
    import uuid as _uuid

    if isinstance(value, (datetime.date, datetime.datetime)):
        return value.isoformat()
    if isinstance(value, _uuid.UUID):
        return str(value)
    if isinstance(value, str):
        try:
            return json.loads(value) if value.startswith('{') else value
        except json.JSONDecodeError:
            return value
    return value
