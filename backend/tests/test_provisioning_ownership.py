"""Schemas are named ``<suffix>_<seat>``, so two courses in one database can want the
same ones. A seat must never be given a schema that belongs to another course's seat,
and removing a course must remove what its roles own — nothing else, and all of it.
"""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from datetime import date

import pytest

from app.services import provisioning


class FakeConnection:
    """Answers the catalogue questions provisioning asks and records the statements."""

    def __init__(self, roles: set[str], schema_owners: dict[str, str]) -> None:
        self.roles = set(roles)
        self.schema_owners = dict(schema_owners)
        self.statements: list[str] = []

    async def fetchval(self, query: str, *args):
        if 'quote_ident' in query:
            return f'"{args[0]}"'
        if 'quote_literal' in query:
            return f"'{args[0]}'"
        if 'pg_roles' in query:
            return 1 if args[0] in self.roles else None
        if 'pg_namespace' in query:
            return self.schema_owners.get(args[0])
        if 'current_database' in query:
            return 'interop_course'
        raise AssertionError(f'unexpected query: {query}')

    async def execute(self, statement: str) -> None:
        self.statements.append(statement)

    @asynccontextmanager
    async def transaction(self):
        self.statements.append('BEGIN')
        yield
        self.statements.append('COMMIT')


def _create(conn: FakeConnection, course: str = 'iat26'):
    return asyncio.run(provisioning.create_seat(
        conn, course, 1, 2, ['kgs', 'isos'], 'a-password', date(2027, 2, 28)))


def test_a_new_seat_gets_its_schemas():
    conn = FakeConnection(roles={'iat26'}, schema_owners={})
    assert _create(conn) == 'iat26_01'
    created = [s for s in conn.statements if s.startswith('CREATE SCHEMA')]
    assert created == ['CREATE SCHEMA "kgs_01" AUTHORIZATION "iat26_01"',
                       'CREATE SCHEMA "isos_01" AUTHORIZATION "iat26_01"']


def test_a_schema_of_another_course_is_never_handed_to_a_seat():
    conn = FakeConnection(roles={'iat26', 'ext27', 'ext27_01'}, schema_owners={'kgs_01': 'ext27_01'})
    with pytest.raises(provisioning.SchemaNameTaken) as caught:
        _create(conn)
    assert caught.value.schema == 'kgs_01' and caught.value.owner == 'ext27_01'
    assert 'ext27_01' in str(caught.value)
    # Nothing was created after the clash, and the seat was not pointed at the schema.
    assert not [s for s in conn.statements if s.startswith('CREATE SCHEMA')]
    assert not [s for s in conn.statements if 'search_path' in s]


def test_resetting_a_seat_keeps_the_schemas_it_owns():
    conn = FakeConnection(roles={'iat26', 'iat26_01'},
                          schema_owners={'kgs_01': 'iat26_01', 'isos_01': 'iat26_01'})
    assert _create(conn) == 'iat26_01'
    assert not [s for s in conn.statements if s.startswith('CREATE SCHEMA')]
    assert any(s.startswith('ALTER ROLE "iat26_01" WITH PASSWORD') for s in conn.statements)


def test_a_seat_is_removed_as_itself_and_never_by_schema_name():
    conn = FakeConnection(roles={'iat26_01'}, schema_owners={'kgs_01': 'ext27_01'})
    asyncio.run(provisioning.drop_seat(conn, 'iat26', 1, 2, ['kgs', 'isos']))
    assert conn.statements == [
        'BEGIN',
        'SET LOCAL ROLE "iat26_01"',            # the API role does not own the seat's schemas
        'DROP OWNED BY "iat26_01" CASCADE',     # the seat's own schemas, and only those
        'RESET ROLE',
        'DROP ROLE "iat26_01"',
        'COMMIT',
    ]
    assert not [s for s in conn.statements if s.startswith('DROP SCHEMA')]


def test_removing_a_course_removes_every_seat_and_the_group():
    conn = FakeConnection(roles={'iat26', 'iat26_01', 'iat26_02'}, schema_owners={})
    asyncio.run(provisioning.drop_course(conn, 'iat26', 2, 2, ['kgs']))
    dropped = [s for s in conn.statements if s.startswith('DROP ROLE')]
    assert dropped == ['DROP ROLE "iat26_01"', 'DROP ROLE "iat26_02"', 'DROP ROLE "iat26"']
    # What the API role granted the group, only the API role can take back — and
    # while any of it stands, the group role cannot be dropped.
    revoked = [s for s in conn.statements if 'REVOKE' in s]
    assert 'REVOKE ALL ON DATABASE "interop_course" FROM "iat26"' in revoked
    assert 'ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON TABLES FROM "iat26"' in revoked
    assert conn.statements.index(revoked[-1]) < conn.statements.index('DROP ROLE "iat26"')


def test_a_seat_that_is_already_gone_is_not_an_error():
    conn = FakeConnection(roles=set(), schema_owners={})
    asyncio.run(provisioning.drop_seat(conn, 'iat26', 1, 2, ['kgs']))
    assert conn.statements == []
