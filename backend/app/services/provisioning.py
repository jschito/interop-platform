"""Course provisioning — the successor of scripts/generate_users.sql.

Creates, resets and removes the PostgreSQL roles and schemas that participants
connect to with QGIS. Everything here runs against the *course* database as the
API role (LOGIN, CREATEROLE, CREATE on the database, but not superuser).

Identifier safety: role and schema names are built from a course code that the
database already constrains to ``^[a-z][a-z0-9_]{1,30}$`` (see the CHECK on
``course.code``), and every statement additionally quotes them with
``quote_ident``. Passwords go through ``quote_literal``. asyncpg cannot bind
parameters in DDL, so this is the boundary that matters — do not remove either half.
"""

import logging
import re
from datetime import date, timedelta

import asyncpg

log = logging.getLogger('interop.provisioning')

# Belt and braces: the same rule as the CHECK constraint on course.code, enforced
# again here so a future caller that bypasses the table cannot inject an identifier.
SAFE_IDENT = re.compile(r'^[a-z][a-z0-9_]{1,30}$')

# Participants share the server, so no single seat may hold it hostage.
SEAT_CONNECTION_LIMIT = 8
SEAT_STATEMENT_TIMEOUT = '15min'
SEAT_IDLE_TX_TIMEOUT = '10min'


class ProvisioningError(RuntimeError):
    pass


class SchemaNameTaken(ProvisioningError):
    """A schema this seat should get exists already and belongs to somebody else.

    Schema names are ``<suffix>_<seat>`` and so are shared by every course in the
    database: two courses with the same suffixes want the same schemas. The seat
    of the second one must not be told it has a schema it cannot use.
    """

    def __init__(self, schema: str, owner: str) -> None:
        super().__init__(
            f'Schema {schema} exists already and belongs to {owner}: another course uses '
            f'the same schema names. Choose other schema names for this course.'
        )
        self.schema = schema
        self.owner = owner


def _check_ident(value: str, what: str) -> str:
    if not SAFE_IDENT.match(value):
        raise ProvisioningError(f'Unsafe {what}: {value!r}')
    return value


def seat_role_name(course_code: str, seat_no: int, pad: int) -> str:
    return f'{course_code}_{seat_no:0{pad}d}'


def schema_name(suffix: str, seat_no: int, pad: int) -> str:
    return f'{suffix}_{seat_no:0{pad}d}'


async def _quote_ident(conn: asyncpg.Connection, value: str) -> str:
    return await conn.fetchval('SELECT quote_ident($1)', value)


async def _quote_literal(conn: asyncpg.Connection, value: str) -> str:
    return await conn.fetchval('SELECT quote_literal($1)', value)


async def _schema_owner(conn: asyncpg.Connection, schema: str) -> str | None:
    """The role a schema belongs to, or None if there is no such schema."""
    return await conn.fetchval(
        'SELECT pg_get_userbyid(nspowner) FROM pg_namespace WHERE nspname = $1', schema
    )


async def _drop_role_and_what_it_owns(conn: asyncpg.Connection, role: str) -> None:
    """Remove a role with everything it owns in the course database.

    The API role created the role but is not a member that inherits from it
    (db/init/10-databases.sh grants SET only, on purpose), so it does not own the
    role's schemas and may not drop them: "must be owner of schema". It may become
    the role, though, and a role may drop what is its own. DROP OWNED removes the
    schemas with their contents and the privileges granted to the role — and
    nothing that belongs to anybody else.
    """
    role_q = await _quote_ident(conn, role)
    async with conn.transaction():
        await conn.execute(f'SET LOCAL ROLE {role_q}')
        await conn.execute(f'DROP OWNED BY {role_q} CASCADE')
        await conn.execute('RESET ROLE')
        await conn.execute(f'DROP ROLE {role_q}')


async def create_course_group(conn: asyncpg.Connection, course_code: str, db_name: str) -> None:
    """Create the course group role and let it into the course database."""
    _check_ident(course_code, 'course code')
    grp = await _quote_ident(conn, course_code)

    exists = await conn.fetchval('SELECT 1 FROM pg_roles WHERE rolname = $1', course_code)
    if not exists:
        await conn.execute(
            f'CREATE ROLE {grp} WITH NOSUPERUSER NOINHERIT NOCREATEDB '
            f'NOCREATEROLE NOREPLICATION NOLOGIN'
        )
        log.info('created group role %s', course_code)

    db = await _quote_ident(conn, db_name)
    await conn.execute(f'GRANT CONNECT ON DATABASE {db} TO {grp}')
    # ili2pg keeps its bookkeeping in public.t_ili2db_*; without DML there the
    # schema import fails with "permission denied for table t_ili2db_settings".
    # This is what scripts/setup_database.sql had to grant by hand.
    await conn.execute(f'GRANT USAGE ON SCHEMA public TO {grp}')
    await conn.execute(
        f'GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {grp}'
    )
    await conn.execute(f'GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {grp}')
    await conn.execute(
        f'ALTER DEFAULT PRIVILEGES IN SCHEMA public '
        f'GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO {grp}'
    )
    await conn.execute(
        f'ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT USAGE, SELECT ON SEQUENCES TO {grp}'
    )


async def create_seat(
    conn: asyncpg.Connection,
    course_code: str,
    seat_no: int,
    pad: int,
    suffixes: list[str],
    password: str,
    valid_until: date,
    timezone: str = 'Europe/Zurich',
) -> str:
    """Create one seat role plus its schemas. Returns the role name.

    Idempotent: an existing role keeps its schemas and only gets its password,
    expiry and limits reapplied.
    """
    _check_ident(course_code, 'course code')
    role = seat_role_name(course_code, seat_no, pad)
    role_q = await _quote_ident(conn, role)
    grp_q = await _quote_ident(conn, course_code)
    pwd_q = await _quote_literal(conn, password)
    until_q = await _quote_literal(conn, valid_until_literal(valid_until, timezone))

    exists = await conn.fetchval('SELECT 1 FROM pg_roles WHERE rolname = $1', role)
    if exists:
        await conn.execute(f'ALTER ROLE {role_q} WITH PASSWORD {pwd_q} VALID UNTIL {until_q}')
    else:
        await conn.execute(
            f'CREATE ROLE {role_q} WITH LOGIN PASSWORD {pwd_q} '
            f'NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION '
            f'VALID UNTIL {until_q} IN ROLE {grp_q}'
        )

    await conn.execute(f'ALTER ROLE {role_q} CONNECTION LIMIT {SEAT_CONNECTION_LIMIT}')
    await conn.execute(f"ALTER ROLE {role_q} SET statement_timeout = '{SEAT_STATEMENT_TIMEOUT}'")
    await conn.execute(
        f"ALTER ROLE {role_q} SET idle_in_transaction_session_timeout = '{SEAT_IDLE_TX_TIMEOUT}'"
    )

    schemas = []
    for suffix in suffixes:
        _check_ident(suffix, 'schema suffix')
        sname = schema_name(suffix, seat_no, pad)
        sname_q = await _quote_ident(conn, sname)
        owner = await _schema_owner(conn, sname)
        if owner is None:
            # AUTHORIZATION makes the seat the owner, which already carries full rights.
            # The legacy script's extra "GRANT ALL ON SCHEMA ... TO <seat>" only worked
            # because it ran as superuser: the API role is neither owner nor grantor here
            # and the statement fails with "permission denied for schema".
            await conn.execute(f'CREATE SCHEMA {sname_q} AUTHORIZATION {role_q}')
        elif owner != role:
            # CREATE SCHEMA IF NOT EXISTS would pass over this in silence and leave
            # the seat with a search_path into somebody else's schema.
            raise SchemaNameTaken(sname, owner)
        schemas.append(sname)

    # Preset search_path so a participant who opens psql or QGIS lands in their own
    # schemas without qualifying every table name (carried over from the .sql script).
    path = ', '.join([await _quote_ident(conn, s) for s in schemas] + ['public'])
    await conn.execute(f'ALTER ROLE {role_q} SET search_path TO {path}')

    return role


async def _revoke_course_group(conn: asyncpg.Connection, course_code: str) -> None:
    """Take back what create_course_group granted, so the group role can be dropped.

    The API role granted these as owner of the database and of schema public, and
    only the grantor can take them back: a DROP OWNED run as the group role leaves
    them in place, and DROP ROLE then fails with "some objects depend on it".
    """
    grp = await _quote_ident(conn, course_code)
    db = await _quote_ident(conn, await conn.fetchval('SELECT current_database()'))
    await conn.execute(f'REVOKE ALL ON DATABASE {db} FROM {grp}')
    await conn.execute(f'REVOKE ALL ON SCHEMA public FROM {grp}')
    await conn.execute(f'REVOKE ALL ON ALL TABLES IN SCHEMA public FROM {grp}')
    await conn.execute(f'REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM {grp}')
    await conn.execute(f'ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON TABLES FROM {grp}')
    await conn.execute(
        f'ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON SEQUENCES FROM {grp}'
    )


async def drop_seat(
    conn: asyncpg.Connection, course_code: str, seat_no: int, pad: int, suffixes: list[str]
) -> None:
    """Drop one seat's role and the schemas it owns. Destructive and irreversible.

    Schemas are removed because the seat owns them, never by their name: a schema
    called like one of this seat's that belongs to another course's seat stays.
    """
    _check_ident(course_code, 'course code')
    role = seat_role_name(course_code, seat_no, pad)
    for suffix in suffixes:
        _check_ident(suffix, 'schema suffix')

    if await conn.fetchval('SELECT 1 FROM pg_roles WHERE rolname = $1', role):
        await _drop_role_and_what_it_owns(conn, role)


async def drop_course(
    conn: asyncpg.Connection,
    course_code: str,
    seat_count: int,
    pad: int,
    suffixes: list[str],
) -> None:
    """Successor of scripts/delete_course.bat — removes every seat and the group."""
    _check_ident(course_code, 'course code')
    for seat_no in range(1, seat_count + 1):
        await drop_seat(conn, course_code, seat_no, pad, suffixes)

    if await conn.fetchval('SELECT 1 FROM pg_roles WHERE rolname = $1', course_code):
        await _revoke_course_group(conn, course_code)
        await _drop_role_and_what_it_owns(conn, course_code)


async def terminate_seat_connections(conn: asyncpg.Connection, role: str) -> int:
    """Kick a seat's open sessions, e.g. before dropping it.

    Returns how many backends were signalled.
    """
    rows = await conn.fetch(
        'SELECT pg_terminate_backend(pid) FROM pg_stat_activity '
        'WHERE usename = $1 AND pid <> pg_backend_pid()',
        role,
    )
    return len(rows)


async def set_seat_expiry(
    conn: asyncpg.Connection,
    course_code: str,
    seat_no: int,
    pad: int,
    valid_until: date,
    timezone: str,
) -> bool:
    """Move one seat's expiry and nothing else. False if the role no longer exists."""
    _check_ident(course_code, 'course code')
    role = seat_role_name(course_code, seat_no, pad)
    if not await conn.fetchval('SELECT 1 FROM pg_roles WHERE rolname = $1', role):
        return False
    role_q = await _quote_ident(conn, role)
    until_q = await _quote_literal(conn, valid_until_literal(valid_until, timezone))
    await conn.execute(f'ALTER ROLE {role_q} VALID UNTIL {until_q}')
    return True


def default_valid_until(ends_on: date, grace_days: int) -> date:
    """The first day on which seat credentials no longer work.

    A course is usable *through* ``ends_on + grace_days`` — that is what "grace
    days after the end" means, and it is the window the database port is open
    for (``services.db_access``). The credentials therefore expire at the start
    of the day after. They used to expire at the start of the last day itself,
    which quietly took the announced last day away.
    """
    return ends_on + timedelta(days=grace_days + 1)


def valid_until_literal(valid_until: date, timezone: str) -> str:
    """``VALID UNTIL`` as midnight in the course's timezone.

    A bare date would be read in the database's own timezone, which is UTC: a
    Swiss course would then lose its last one or two hours, or gain them.
    """
    return f'{valid_until.isoformat()} 00:00:00 {timezone}'
