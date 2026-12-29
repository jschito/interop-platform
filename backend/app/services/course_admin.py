"""Changing a course after it was created.

The dates are the delicate part. They are stored in the application database,
but their consequences live elsewhere: when every seat's credentials stop working
is a role attribute in the course database, and whether the database port is
open at all follows from them through ``services.db_access``. Both databases
therefore change together or not at all — the same shape as course creation.
"""

import logging
from datetime import date

import asyncpg
from starlette.concurrency import run_in_threadpool

from app.config import Settings
from app.db import app_pool, course_pool
from app.schemas import CourseCreate
from app.security import audit, encrypt_secret, generate_db_password, hash_password
from app.services import provisioning

log = logging.getLogger('interop.course_admin')


class CourseNotFound(LookupError):
    pass


class InvalidCourseChange(ValueError):
    pass


async def update_course(
    settings: Settings,
    code: str,
    *,
    title: str | None = None,
    starts_on: date | None = None,
    ends_on: date | None = None,
    grace_days: int | None = None,
    is_open: bool | None = None,
    enrollment_key: str | None = None,
    actor_id: str | None = None,
) -> asyncpg.Record:
    """Apply a partial change and return the updated course row.

    ``None`` leaves a field as it is. For ``enrollment_key``, an empty string
    removes the key — which turns self-registration off — and anything else
    replaces it.
    """
    # argon2 is deliberately slow; keep it off the event loop.
    key_hash: str | None = None
    if enrollment_key:
        key_hash = await run_in_threadpool(hash_password, enrollment_key)

    async with app_pool().acquire() as conn, conn.transaction():
        course = await conn.fetchrow('SELECT * FROM course WHERE code = $1 FOR UPDATE', code)
        if course is None:
            raise CourseNotFound(code)

        new = {
            'title': course['title'] if title is None else title,
            'starts_on': course['starts_on'] if starts_on is None else starts_on,
            'ends_on': course['ends_on'] if ends_on is None else ends_on,
            'grace_days': course['grace_days'] if grace_days is None else grace_days,
            'is_open': course['is_open'] if is_open is None else is_open,
        }
        if new['ends_on'] < new['starts_on']:
            raise InvalidCourseChange('ends_on must not be before starts_on')

        new_key_hash = course['enrollment_key_hash']
        key_change = None
        if enrollment_key is not None:
            new_key_hash = key_hash if enrollment_key else None
            key_change = 'replaced' if enrollment_key else 'removed'

        updated = await conn.fetchrow(
            'UPDATE course SET title = $2, starts_on = $3, ends_on = $4, grace_days = $5, '
            'is_open = $6, enrollment_key_hash = $7 WHERE id = $1 RETURNING *',
            course['id'],
            new['title'],
            new['starts_on'],
            new['ends_on'],
            new['grace_days'],
            new['is_open'],
            new_key_hash,
        )

        # Only the end and the grace period move the credentials' expiry: roles
        # have no "valid from", so a later start is enforced by the port gate alone.
        seats_moved = 0
        valid_until = None
        if (new['ends_on'], new['grace_days']) != (course['ends_on'], course['grace_days']):
            valid_until = provisioning.default_valid_until(new['ends_on'], new['grace_days'])
            async with course_pool().acquire() as cconn, cconn.transaction():
                for seat_no in range(1, course['seat_count'] + 1):
                    if await provisioning.set_seat_expiry(
                        cconn,
                        code,
                        seat_no,
                        course['seat_pad'],
                        valid_until,
                        settings.course_timezone,
                    ):
                        seats_moved += 1

        changes: dict = {
            field: [str(course[field]), str(value)]
            for field, value in new.items()
            if course[field] != value
        }
        if key_change:
            # Never the key itself, not even hashed.
            changes['enrollment_key'] = key_change
        if valid_until is not None:
            changes['seats_valid_until'] = str(valid_until)
            changes['seats_moved'] = seats_moved
        await audit(conn, actor_id, 'course.update', code, changes)

    log.info('course %s updated: %s', code, ', '.join(changes) or 'no change')
    return updated


class CourseExists(Exception):
    pass


async def create_course(settings: Settings, body: CourseCreate, user_id) -> asyncpg.Record:
    """Create a course row and provision every seat role and schema.

    Both databases are changed inside transactions, the application's around the other,
    so a failure leaves neither a course nor roles nobody knows about. Raises
    CourseExists, or provisioning.SchemaNameTaken.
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
                user_id,
            )
        except asyncpg.UniqueViolationError as exc:
            raise CourseExists(body.code) from exc

        valid_until = provisioning.default_valid_until(body.ends_on, body.grace_days)
        seat_rows: list[tuple[int, str, str]] = []

        cpool = course_pool()
        async with cpool.acquire() as cconn, cconn.transaction():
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

        await conn.executemany(
            'INSERT INTO seat (course_id, seat_no, db_role, db_password_enc) '
            'VALUES ($1, $2, $3, $4)',
            [(course['id'], n, r, p) for n, r, p in seat_rows],
        )
        await audit(
            conn,
            str(user_id),
            'course.create',
            body.code,
            {'seats': body.seat_count, 'suffixes': body.schema_suffixes},
        )

    log.info('provisioned course %s with %d seats', body.code, body.seat_count)
    return course
