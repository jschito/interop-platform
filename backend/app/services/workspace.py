"""The local mode: one person, one workspace, no sign-in (PLATFORM_MODE=local).

Everything the exercises need — a database role and the schemas for KGS, ISOS and the
result — exists in the course mode as a seat in a course. The local mode uses exactly
that, and only takes the administration away: at the start, one course with one seat is
set up for the first administrator, who is who works here. So every page, tool and
exercise is the same in both modes, and switching to PLATFORM_MODE=course keeps the
account (its password is in the env file) and the data.
"""

from __future__ import annotations

import logging
import secrets
from datetime import date

import asyncpg

from app.config import Settings
from app.db import app_pool
from app.schemas import CourseCreate
from app.security import hash_password
from app.services import course_admin, provisioning

log = logging.getLogger('interop.workspace')

# Reserved: no course can take this code, and its dates open no database port.
CODE = 'local'
NEVER_ENDS = date(2099, 12, 31)
SCHEMAS = ['kgs', 'isos', 'result']

_OWNER = ("SELECT id, email, display_name, role, is_active, sessions_valid_from, terms_version "
          "FROM app_user WHERE role = 'admin' AND is_active ORDER BY created_at LIMIT 1")


async def owner() -> asyncpg.Record:
    """The account the local mode works with: the first administrator."""
    pool = app_pool()
    row = await pool.fetchrow(_OWNER)
    if row is None:
        # No administrator in the env file. The password is thrown away: nobody signs in.
        await pool.execute(
            "INSERT INTO app_user (email, password_hash, display_name, role) "
            "VALUES ('local@example.org', $1, '', 'admin')", hash_password(secrets.token_urlsafe(32)))
        row = await pool.fetchrow(_OWNER)
    return row


async def ensure(settings: Settings, today: date) -> None:
    """Give the owner a workspace, unless there is one (or a seat from the course mode)."""
    user = await owner()
    pool = app_pool()
    if await pool.fetchval(
        'SELECT 1 FROM seat s JOIN course c ON c.id = s.course_id WHERE s.claimed_by = $1 '
        'AND c.ends_on + c.grace_days >= $2', user['id'], today,
    ):
        return

    def wanted(schemas: list[str]) -> CourseCreate:
        return CourseCreate(code=CODE, title='My workspace', seat_count=1, schema_suffixes=schemas,
                            starts_on=today, ends_on=NEVER_ENDS, grace_days=0)
    if not await pool.fetchval('SELECT 1 FROM course WHERE code = $1', CODE):
        try:
            await course_admin.create_course(settings, wanted(SCHEMAS), user['id'])
        except provisioning.SchemaNameTaken:
            # A course on this installation already has kgs_01 …; leave it alone.
            await course_admin.create_course(
                settings, wanted([f'my_{s}' for s in SCHEMAS]), user['id'])
        # Not a course anybody can join.
        await pool.execute('UPDATE course SET is_open = false WHERE code = $1', CODE)
    await pool.execute(
        'UPDATE seat SET claimed_by = $1, claimed_at = now() WHERE seat_no = 1 '
        'AND course_id = (SELECT id FROM course WHERE code = $2)', user['id'], CODE)
    log.info('local workspace ready')
