"""Course administration and seat handling.

Replaces generate_users.bat, reset_passwords.bat, delete_course.bat and
generate_env_files.py.
"""

import csv
import io
import logging

import asyncpg
from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.config import Settings, get_settings
from app.db import app_pool, course_pool
from app.schemas import (
    ClaimSeatRequest,
    CourseCreate,
    CourseOut,
    CourseUpdate,
    SeatCredentials,
    SeatOut,
)
from app.security import (
    audit,
    current_user,
    decrypt_secret,
    encrypt_secret,
    generate_db_password,
    hash_password,
    require_admin,
    require_staff,
    terms_accepted,
    verify_password,
)
from app.services import course_admin, provisioning

log = logging.getLogger('interop.courses')

router = APIRouter(prefix='/api/v1', tags=['courses'])


def _course_out(row: asyncpg.Record, seats_claimed: int = 0) -> CourseOut:
    return CourseOut(
        id=str(row['id']),
        code=row['code'],
        title=row['title'],
        description=row['description'],
        seat_count=row['seat_count'],
        seat_pad=row['seat_pad'],
        schema_suffixes=list(row['schema_suffixes']),
        starts_on=row['starts_on'],
        ends_on=row['ends_on'],
        grace_days=row['grace_days'],
        is_open=row['is_open'],
        has_enrollment_key=row['enrollment_key_hash'] is not None,
        seats_claimed=seats_claimed,
        created_at=row['created_at'],
    )


def _credentials(
    settings: Settings, course: asyncpg.Record, seat: asyncpg.Record
) -> SeatCredentials:
    password = decrypt_secret(settings, seat['db_password_enc'])
    host = settings.course_db_public_host
    port = settings.course_db_public_port
    db = settings.course_db_name
    schemas = [
        provisioning.schema_name(s, seat['seat_no'], course['seat_pad'])
        for s in course['schema_suffixes']
    ]
    return SeatCredentials(
        db_role=seat['db_role'],
        db_password=password,
        host=host,
        port=port,
        database=db,
        schemas=schemas,
        psql_command=(
            f'psql "host={host} port={port} dbname={db} '
            f'user={seat["db_role"]} sslmode=require"'
        ),
        connection_uri=(
            f'postgresql://{seat["db_role"]}@{host}:{port}/{db}?sslmode=require'
        ),
    )


# ------------------------------------------------------- staff endpoints


@router.post('/admin/courses', response_model=CourseOut, status_code=status.HTTP_201_CREATED)
async def create_course(
    body: CourseCreate,
    user: asyncpg.Record = Depends(require_staff),
    settings: Settings = Depends(get_settings),
) -> CourseOut:
    """Create a course and provision every seat role and schema.

    The application rows and the PostgreSQL objects are each created inside their own
    transaction, and the application transaction wraps the provisioning call. A
    failure at any point therefore leaves neither an orphan course row nor a set of
    roles nobody knows about — retrying with the same code stays possible.
    """
    pool = app_pool()
    async with pool.acquire() as conn, conn.transaction():
        try:
            course = await conn.fetchrow(
                'INSERT INTO course (code, title, description, seat_count, seat_pad, '
                ' schema_suffixes, starts_on, ends_on, grace_days, enrollment_key_hash, '
                ' created_by) '
                'VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11) RETURNING *',
                body.code,
                body.title,
                body.description,
                body.seat_count,
                body.seat_pad,
                body.schema_suffixes,
                body.starts_on,
                body.ends_on,
                body.grace_days,
                hash_password(body.enrollment_key) if body.enrollment_key else None,
                user['id'],
            )
        except asyncpg.UniqueViolationError:
            raise HTTPException(status.HTTP_409_CONFLICT, f'Course {body.code} already exists')

        valid_until = provisioning.default_valid_until(body.ends_on, body.grace_days)
        seat_rows: list[tuple[int, str, str]] = []

        cpool = course_pool()
        try:
            async with cpool.acquire() as cconn:
                async with cconn.transaction():
                    await provisioning.create_course_group(cconn, body.code, settings.course_db_name)
                    for seat_no in range(1, body.seat_count + 1):
                        password = generate_db_password()
                        role = await provisioning.create_seat(
                            cconn,
                            body.code,
                            seat_no,
                            body.seat_pad,
                            body.schema_suffixes,
                            password,
                            valid_until,
                            timezone=settings.course_timezone,
                        )
                        seat_rows.append((seat_no, role, encrypt_secret(settings, password)))
        except provisioning.SchemaNameTaken as exc:
            # Both transactions roll back: no course row, no roles, no schemas.
            raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc

        await conn.executemany(
            'INSERT INTO seat (course_id, seat_no, db_role, db_password_enc) '
            'VALUES ($1, $2, $3, $4)',
            [(course['id'], n, r, p) for n, r, p in seat_rows],
        )
        await audit(
            conn,
            str(user['id']),
            'course.create',
            body.code,
            {'seats': body.seat_count, 'suffixes': body.schema_suffixes},
        )

    log.info('provisioned course %s with %d seats', body.code, body.seat_count)
    return _course_out(course)


@router.get('/admin/courses', response_model=list[CourseOut])
async def list_courses(_: asyncpg.Record = Depends(require_staff)) -> list[CourseOut]:
    rows = await app_pool().fetch(
        'SELECT c.*, count(s.claimed_by) AS claimed '
        'FROM course c LEFT JOIN seat s ON s.course_id = c.id '
        'GROUP BY c.id ORDER BY c.starts_on DESC'
    )
    return [_course_out(r, r['claimed']) for r in rows]


@router.get('/admin/courses/{code}/seats', response_model=list[SeatOut])
async def list_seats(code: str, _: asyncpg.Record = Depends(require_staff)) -> list[SeatOut]:
    rows = await app_pool().fetch(
        'SELECT s.id, s.seat_no, s.db_role, s.claimed_at, u.email AS claimed_by_email '
        'FROM seat s JOIN course c ON c.id = s.course_id '
        'LEFT JOIN app_user u ON u.id = s.claimed_by '
        'WHERE c.code = $1 ORDER BY s.seat_no',
        code,
    )
    return [
        SeatOut(
            id=str(r['id']),
            seat_no=r['seat_no'],
            db_role=r['db_role'],
            claimed_by_email=r['claimed_by_email'],
            claimed_at=r['claimed_at'],
        )
        for r in rows
    ]


@router.get('/admin/courses/{code}/credentials.csv')
async def download_credentials(
    code: str,
    user: asyncpg.Record = Depends(require_staff),
    settings: Settings = Depends(get_settings),
) -> Response:
    """The successor of user_credentials.csv — generated on demand, never stored.

    Downloading it is audit-logged: it exposes every seat password at once.
    """
    pool = app_pool()
    course = await pool.fetchrow('SELECT * FROM course WHERE code = $1', code)
    if course is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Course not found')
    seats = await pool.fetch(
        'SELECT * FROM seat WHERE course_id = $1 ORDER BY seat_no', course['id']
    )

    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=';')
    writer.writerow(['seat_no', 'db_role', 'db_password', 'host', 'port', 'database', 'sslmode'])
    for seat in seats:
        creds = _credentials(settings, course, seat)
        writer.writerow([
            seat['seat_no'], creds.db_role, creds.db_password,
            creds.host, creds.port, creds.database, creds.sslmode,
        ])

    async with pool.acquire() as conn:
        await audit(conn, str(user['id']), 'course.credentials_export', code,
                    {'seats': len(seats)})

    return Response(
        content=buf.getvalue(),
        media_type='text/csv',
        headers={'Content-Disposition': f'attachment; filename="{code}_credentials.csv"'},
    )


@router.patch('/admin/courses/{code}', response_model=CourseOut)
async def patch_course(
    code: str,
    body: CourseUpdate,
    user: asyncpg.Record = Depends(require_staff),
    settings: Settings = Depends(get_settings),
) -> CourseOut:
    """Change dates, grace period, title, registration or enrollment key.

    Moving the end or the grace period moves every seat's credential expiry in the
    same step, and with it the days on which the database port is open.
    """
    try:
        updated = await course_admin.update_course(
            settings,
            code,
            **body.model_dump(exclude_unset=True),
            actor_id=str(user['id']),
        )
    except course_admin.CourseNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Course not found')
    except course_admin.InvalidCourseChange as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc))

    claimed = await app_pool().fetchval(
        'SELECT count(*) FROM seat WHERE course_id = $1 AND claimed_by IS NOT NULL',
        updated['id'],
    )
    return _course_out(updated, claimed)


@router.post('/admin/courses/{code}/seats/{seat_no}/reset', response_model=SeatCredentials)
async def reset_seat_password(
    code: str,
    seat_no: int,
    user: asyncpg.Record = Depends(require_staff),
    settings: Settings = Depends(get_settings),
) -> SeatCredentials:
    """Successor of reset_passwords.bat, for a single seat."""
    pool = app_pool()
    course = await pool.fetchrow('SELECT * FROM course WHERE code = $1', code)
    if course is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Course not found')
    seat = await pool.fetchrow(
        'SELECT * FROM seat WHERE course_id = $1 AND seat_no = $2', course['id'], seat_no
    )
    if seat is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Seat not found')

    password = generate_db_password()
    valid_until = provisioning.default_valid_until(course['ends_on'], course['grace_days'])
    async with course_pool().acquire() as cconn:
        await provisioning.create_seat(
            cconn, code, seat_no, course['seat_pad'],
            list(course['schema_suffixes']), password, valid_until,
            timezone=settings.course_timezone,
        )

    enc = encrypt_secret(settings, password)
    async with pool.acquire() as conn:
        updated = await conn.fetchrow(
            'UPDATE seat SET db_password_enc = $2 WHERE id = $1 RETURNING *', seat['id'], enc
        )
        await audit(conn, str(user['id']), 'seat.password_reset', f'{code}/{seat_no}')
    return _credentials(settings, course, updated)


@router.delete('/admin/courses/{code}', status_code=status.HTTP_204_NO_CONTENT)
async def delete_course(
    code: str,
    user: asyncpg.Record = Depends(require_admin),
    settings: Settings = Depends(get_settings),
) -> None:
    """Successor of delete_course.bat. Drops every schema, role and row. Irreversible.

    Admin only — an instructor can create and reset, but not destroy.
    """
    pool = app_pool()
    course = await pool.fetchrow('SELECT * FROM course WHERE code = $1', code)
    if course is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Course not found')

    async with course_pool().acquire() as cconn:
        # Open QGIS sessions would otherwise block DROP ROLE.
        for seat_no in range(1, course['seat_count'] + 1):
            role = provisioning.seat_role_name(code, seat_no, course['seat_pad'])
            await provisioning.terminate_seat_connections(cconn, role)
        async with cconn.transaction():
            await provisioning.drop_course(
                cconn, code, course['seat_count'], course['seat_pad'],
                list(course['schema_suffixes']),
            )

    async with pool.acquire() as conn:
        await conn.execute('DELETE FROM course WHERE id = $1', course['id'])
        await audit(conn, str(user['id']), 'course.delete', code,
                    {'seats': course['seat_count']})
    log.warning('course %s deleted by %s', code, user['email'])


# --------------------------------------------------- participant endpoints


@router.post('/seats/claim', response_model=SeatCredentials)
async def claim_seat(
    body: ClaimSeatRequest,
    user: asyncpg.Record = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> SeatCredentials:
    """Take the lowest free seat in a course, proving membership with the key.

    A seat is a database login on the operator's server, so nobody gets one without
    having accepted the terms of use in their current version. The frontend asks
    before it shows this page; the check here covers scripted access.
    """
    if not terms_accepted(user['terms_version'], settings):
        raise HTTPException(status.HTTP_403_FORBIDDEN, 'Accept the terms of use first')
    pool = app_pool()
    async with pool.acquire() as conn:
        course = await conn.fetchrow('SELECT * FROM course WHERE code = $1', body.course_code)
        if course is None or not course['is_open']:
            raise HTTPException(status.HTTP_404_NOT_FOUND, 'Course not found or closed')
        if not course['enrollment_key_hash'] or not verify_password(
            course['enrollment_key_hash'], body.enrollment_key
        ):
            raise HTTPException(status.HTTP_403_FORBIDDEN, 'Invalid enrollment key')

        existing = await conn.fetchrow(
            'SELECT * FROM seat WHERE course_id = $1 AND claimed_by = $2',
            course['id'], user['id'],
        )
        if existing is not None:
            return _credentials(settings, course, existing)

        async with conn.transaction():
            # SKIP LOCKED: two participants clicking at the same moment get
            # different seats instead of one of them waiting or failing.
            seat = await conn.fetchrow(
                'SELECT * FROM seat WHERE course_id = $1 AND claimed_by IS NULL '
                'ORDER BY seat_no FOR UPDATE SKIP LOCKED LIMIT 1',
                course['id'],
            )
            if seat is None:
                raise HTTPException(status.HTTP_409_CONFLICT, 'No free seats left in this course')
            claimed = await conn.fetchrow(
                'UPDATE seat SET claimed_by = $2, claimed_at = now() WHERE id = $1 RETURNING *',
                seat['id'], user['id'],
            )
            await audit(conn, str(user['id']), 'seat.claim',
                        f'{body.course_code}/{seat["seat_no"]}')
    return _credentials(settings, course, claimed)


@router.get('/seats/mine', response_model=list[SeatCredentials])
async def my_seats(
    user: asyncpg.Record = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> list[SeatCredentials]:
    rows = await app_pool().fetch(
        'SELECT s.*, c.seat_pad, c.schema_suffixes, c.code '
        'FROM seat s JOIN course c ON c.id = s.course_id WHERE s.claimed_by = $1 '
        'ORDER BY c.starts_on DESC',
        user['id'],
    )
    return [_credentials(settings, r, r) for r in rows]
