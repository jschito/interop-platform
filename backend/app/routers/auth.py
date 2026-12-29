import asyncpg
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from app.config import Settings, get_settings
from app.db import app_pool
from app.ratelimit import account_limiter, address_limiter, client_ip
from app.schemas import LoginRequest, PasswordChange, RegisterRequest, UserOut
from app.security import (
    SESSION_COOKIE,
    audit,
    current_user,
    dummy_verify,
    hash_password,
    issue_token,
    password_work,
    terms_accepted,
    verify_password,
)
from app.services import workspace

router = APIRouter(prefix='/api/v1/auth', tags=['auth'])


def _user_out(row: asyncpg.Record, settings: Settings) -> UserOut:
    """The account as the frontend sees it, including whether the terms are accepted."""
    return UserOut(
        id=str(row['id']),
        email=row['email'],
        display_name=row['display_name'],
        role=row['role'],
        terms_accepted=terms_accepted(row['terms_version'], settings),
        terms_version=settings.terms_version,
        mode=settings.platform_mode,
    )


def _set_session_cookie(response: Response, settings: Settings, token: str) -> None:
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=settings.session_hours * 3600,
        httponly=True,
        # Behind Traefik the app is always HTTPS; only local dev is plain HTTP.
        secure=not settings.is_dev,
        samesite='lax',
        path='/',
    )


@router.post('/login', response_model=UserOut)
async def login(
    body: LoginRequest,
    request: Request,
    response: Response,
    settings: Settings = Depends(get_settings),
) -> UserOut:
    ip = client_ip(request)
    with address_limiter.failures(f'login:{ip}'), \
            account_limiter.failures(f'login:{ip}:{body.email.lower()}'):
        row = await _authenticate(body)
    _set_session_cookie(response, settings, issue_token(settings, str(row['id']), row['role']))
    return _user_out(row, settings)


async def _authenticate(body: LoginRequest) -> asyncpg.Record:
    pool = app_pool()
    row = await pool.fetchrow(
        'SELECT id, email, display_name, role, is_active, password_hash, terms_version '
        'FROM app_user WHERE email = $1',
        body.email,
    )
    # Same message and the same work either way, so the response reveals nothing
    # about whether an address is registered: on a miss we still spend one argon2
    # verification against a dummy hash before answering.
    # argon2 is deliberately expensive (64 MiB, several passes); running it on the
    # event loop would let a burst of logins — a whole class signing in at once —
    # block every other request. password_work runs it in a thread, a few at a time.
    if row is None:
        await password_work(dummy_verify)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, 'Invalid email or password')
    if not await password_work(verify_password, row['password_hash'], body.password):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, 'Invalid email or password')
    if not row['is_active']:
        raise HTTPException(status.HTTP_403_FORBIDDEN, 'Account disabled')

    await pool.execute('UPDATE app_user SET last_login_at = now() WHERE id = $1', row['id'])
    return row


@router.post('/register', response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def register(
    body: RegisterRequest,
    request: Request,
    response: Response,
    settings: Settings = Depends(get_settings),
) -> UserOut:
    """Self-registration, gated by a course enrollment key.

    The key is verified here but the seat is *not* claimed yet — the participant
    does that from the dashboard, so a mistyped registration does not burn a seat.

    An account exists only with the terms of use accepted; the version and the time
    are stored with it (migration 009). Where no operator is configured there are no
    terms, and nothing is stored as accepted.
    """
    with address_limiter.failures(f'register:{client_ip(request)}'):
        row = await _create_account(body, settings)
    _set_session_cookie(response, settings, issue_token(settings, str(row['id']), row['role']))
    return _user_out(row, settings)


async def _create_account(body: RegisterRequest, settings: Settings) -> asyncpg.Record:
    terms_apply = settings.operator_configured
    if terms_apply and not body.accept_terms:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, 'The terms of use must be accepted')
    pool = app_pool()
    course = await pool.fetchrow(
        'SELECT id, enrollment_key_hash, is_open FROM course WHERE code = $1',
        body.course_code,
    )
    if course is None or not course['is_open'] or not course['enrollment_key_hash']:
        raise HTTPException(status.HTTP_403_FORBIDDEN, 'Unknown course or registration closed')
    if not await password_work(
            verify_password, course['enrollment_key_hash'], body.enrollment_key):
        raise HTTPException(status.HTTP_403_FORBIDDEN, 'Invalid enrollment key')

    password_hash = await password_work(hash_password, body.password)
    async with pool.acquire() as conn:
        try:
            row = await conn.fetchrow(
                'INSERT INTO app_user '
                '(email, password_hash, display_name, role, terms_version, terms_accepted_at) '
                "VALUES ($1, $2, $3, 'student', $4::text, "
                'CASE WHEN $4::text IS NULL THEN NULL ELSE now() END) '
                'RETURNING id, email, display_name, role, terms_version',
                body.email,
                password_hash,
                body.display_name,
                settings.terms_version if terms_apply else None,
            )
        except asyncpg.UniqueViolationError:
            raise HTTPException(status.HTTP_409_CONFLICT, 'This email is already registered')
        await audit(conn, str(row['id']), 'user.register', body.email,
                    {'course': body.course_code,
                     'terms_version': settings.terms_version if terms_apply else None})
    return row


@router.post('/logout', status_code=status.HTTP_204_NO_CONTENT)
async def logout(response: Response) -> None:
    response.delete_cookie(SESSION_COOKIE, path='/')


@router.get('/me', response_model=UserOut)
async def me(
    request: Request,
    response: Response,
    settings: Settings = Depends(get_settings),
) -> UserOut:
    """Who is signed in. In the local mode this is also the sign-in.

    The local mode still works with a session cookie instead of letting every request
    pass: the cookie is SameSite=Lax, so another website open in the same browser cannot
    use this platform behind the owner's back.
    """
    try:
        user = await current_user(request, settings)
    except HTTPException:
        if not settings.is_local:
            raise
        user = None
    if settings.is_local:
        owner = await workspace.owner()
        if user is None or user['id'] != owner['id']:
            user = owner
            _set_session_cookie(
                response, settings, issue_token(settings, str(owner['id']), owner['role']))
    return _user_out(user, settings)


@router.post('/terms', response_model=UserOut)
async def accept_terms(
    user: asyncpg.Record = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> UserOut:
    """Accept the terms of use in their current version.

    For accounts created before the terms existed, and for everyone after the
    version was bumped. Calling it is the acceptance: the frontend sends the request
    only from the dialog in which the box was ticked. The audit entry keeps the
    version, so an earlier acceptance stays traceable once the column moves on.
    """
    pool = app_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            'UPDATE app_user SET terms_version = $2, terms_accepted_at = now() WHERE id = $1 '
            'RETURNING id, email, display_name, role, terms_version',
            user['id'],
            settings.terms_version,
        )
        await audit(conn, str(user['id']), 'user.terms_accept', user['email'],
                    {'terms_version': settings.terms_version})
    return _user_out(row, settings)


@router.post('/password', status_code=status.HTTP_204_NO_CONTENT)
async def change_password(
    body: PasswordChange,
    response: Response,
    user: asyncpg.Record = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> None:
    pool = app_pool()
    current_hash = await pool.fetchval(
        'SELECT password_hash FROM app_user WHERE id = $1', user['id']
    )
    if not await password_work(verify_password, current_hash, body.current_password):
        raise HTTPException(status.HTTP_403_FORBIDDEN, 'Current password is incorrect')
    new_hash = await password_work(hash_password, body.new_password)
    async with pool.acquire() as conn:
        # Moving the revocation cut-off to now() invalidates every session issued
        # before this moment — so a password change ends any session an attacker
        # may hold, which is the whole point of changing it after a theft.
        await conn.execute(
            'UPDATE app_user SET password_hash = $2, sessions_valid_from = now() WHERE id = $1',
            user['id'],
            new_hash,
        )
        await audit(conn, str(user['id']), 'user.password_change', user['email'])
    # The caller's own session is one of those just revoked, so hand them a fresh
    # cookie in the same response — they stay signed in, everyone else is out.
    _set_session_cookie(response, settings, issue_token(settings, str(user['id']), user['role']))
