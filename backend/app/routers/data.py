"""Data visualisation — layer list, GeoJSON for the map, attribute table, read-only SQL.

Every query here runs on a connection opened **as the participant's own seat role**,
inside a read-only transaction. The application never decides what a user may see:
PostgreSQL does, with the same grants that apply when they connect from QGIS.
"""

import json
from typing import Any

import asyncpg
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.config import Settings, get_settings
from app.db import app_pool
from app.schemas import LayerOut, QueryRequest
from app.security import current_user, decrypt_secret

router = APIRouter(prefix='/api/v1/data', tags=['data'])

# A map request that returns more than this is a mistake, not a visualisation.
MAX_FEATURES = 20_000
STATEMENT_TIMEOUT_MS = 20_000


async def _seat(user_id) -> asyncpg.Record:
    row = await app_pool().fetchrow(
        'SELECT s.*, c.seat_pad, c.schema_suffixes, c.code '
        'FROM seat s JOIN course c ON c.id = s.course_id '
        'WHERE s.claimed_by = $1 ORDER BY c.starts_on DESC LIMIT 1',
        user_id,
    )
    if row is None:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            'Claim a course seat first — the data views work on your own schemas.',
        )
    return row


def _seat_schemas(seat: asyncpg.Record) -> list[str]:
    pad, no = seat['seat_pad'], seat['seat_no']
    return [f'{suffix}_{no:0{pad}d}' for suffix in seat['schema_suffixes']]


async def _connect_as_seat(settings: Settings, seat: asyncpg.Record) -> asyncpg.Connection:
    password = decrypt_secret(settings, seat['db_password_enc'])
    conn = await asyncpg.connect(
        host=settings.course_db_internal_host,
        port=settings.course_db_internal_port,
        database=settings.course_db_name,
        user=seat['db_role'],
        password=password,
        timeout=10,
    )
    # Read-only for the whole session: even a statement that slips past validation
    # cannot write. Combined with the seat's own grants this is the real boundary.
    await conn.execute(f"SET statement_timeout = {STATEMENT_TIMEOUT_MS}")
    await conn.execute('SET default_transaction_read_only = on')
    return conn


@router.get('/layers', response_model=list[LayerOut])
async def list_layers(
    user: asyncpg.Record = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> list[LayerOut]:
    """Every table in the seat's schemas, with its geometry column if it has one."""
    seat = await _seat(user['id'])
    schemas = _seat_schemas(seat)
    conn = await _connect_as_seat(settings, seat)
    try:
        rows = await conn.fetch(
            """
            SELECT t.table_schema  AS schema_name,
                   t.table_name    AS table_name,
                   g.f_geometry_column AS geometry_column,
                   g.type          AS geometry_type,
                   g.srid          AS srid,
                   COALESCE(c.reltuples, 0)::bigint AS row_count_estimate
            FROM information_schema.tables t
            LEFT JOIN geometry_columns g
                   ON g.f_table_schema = t.table_schema
                  AND g.f_table_name   = t.table_name
            LEFT JOIN pg_class c
                   ON c.relname = t.table_name
                  AND c.relnamespace = t.table_schema::regnamespace
            WHERE t.table_schema = ANY($1::text[])
              AND t.table_type = 'BASE TABLE'
            ORDER BY (g.f_geometry_column IS NULL), t.table_schema, t.table_name
            """,
            schemas,
        )
    finally:
        await conn.close()

    return [
        LayerOut(
            schema_name=r['schema_name'],
            table_name=r['table_name'],
            geometry_column=r['geometry_column'],
            geometry_type=r['geometry_type'],
            srid=r['srid'],
            row_count_estimate=max(0, r['row_count_estimate']),
        )
        for r in rows
    ]


@router.get('/layers/{schema_name}/{table_name}/geojson')
async def layer_geojson(
    schema_name: str,
    table_name: str,
    limit: int = Query(default=5000, ge=1, le=MAX_FEATURES),
    geometry_column: str | None = Query(default=None),
    user: asyncpg.Record = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """Reproject to WGS84 and return a FeatureCollection for the web map.

    INTERLIS classes routinely carry more than one geometry (KGS_Objekt has both
    `flaechen` and `punktkoordinate`), so the column is selectable. It is looked up
    in geometry_columns rather than trusted, which is also what keeps the identifier
    safe for the format() below.
    """
    seat = await _seat(user['id'])
    if schema_name not in _seat_schemas(seat):
        raise HTTPException(status.HTTP_403_FORBIDDEN, 'Not one of your schemas')

    conn = await _connect_as_seat(settings, seat)
    try:
        geom_col = await conn.fetchval(
            'SELECT f_geometry_column FROM geometry_columns '
            'WHERE f_table_schema = $1 AND f_table_name = $2 '
            '  AND ($3::text IS NULL OR f_geometry_column = $3) '
            'ORDER BY f_geometry_column LIMIT 1',
            schema_name, table_name, geometry_column,
        )
        if not geom_col:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                'No such geometry column on this table'
                if geometry_column
                else 'This table has no geometry column',
            )

        # format() with %I quotes the identifiers server-side; the values still
        # arrive as bind parameters, so nothing is concatenated in Python.
        payload = await conn.fetchval(
            """
            SELECT format(
              'SELECT jsonb_build_object(
                 ''type'', ''FeatureCollection'',
                 ''features'', COALESCE(jsonb_agg(f), ''[]''::jsonb))
               FROM (
                 SELECT jsonb_build_object(
                   ''type'', ''Feature'',
                   ''geometry'', ST_AsGeoJSON(ST_Transform(%I, 4326))::jsonb,
                   ''properties'', to_jsonb(t) - %L
                 ) AS f
                 FROM %I.%I t
                 WHERE %I IS NOT NULL
                 LIMIT %s
               ) sub',
              $1::text, $1::text, $2::text, $3::text, $1::text, $4::int)
            """,
            # format() is VARIADIC "any", so PostgreSQL cannot infer the parameter
            # types on its own and fails with "could not determine data type of
            # parameter $1". The casts are required, not cosmetic.
            geom_col, schema_name, table_name, limit,
        )
        result = await conn.fetchval(payload)
    finally:
        await conn.close()

    return json.loads(result) if isinstance(result, str) else result


@router.get('/layers/{schema_name}/{table_name}/rows')
async def layer_rows(
    schema_name: str,
    table_name: str,
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    user: asyncpg.Record = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """Attribute table. Geometry columns come back as WKT so the grid stays readable."""
    seat = await _seat(user['id'])
    if schema_name not in _seat_schemas(seat):
        raise HTTPException(status.HTTP_403_FORBIDDEN, 'Not one of your schemas')

    conn = await _connect_as_seat(settings, seat)
    try:
        sql = await conn.fetchval(
            # Casts required: format() is VARIADIC "any" (see layer_geojson).
            "SELECT format('SELECT * FROM %I.%I LIMIT %s OFFSET %s', "
            '$1::text, $2::text, $3::int, $4::int)',
            schema_name, table_name, limit, offset,
        )
        rows = await conn.fetch(sql)
    finally:
        await conn.close()

    return {
        'columns': list(rows[0].keys()) if rows else [],
        'rows': [{k: _jsonable(v) for k, v in r.items()} for r in rows],
    }


@router.post('/query')
async def run_query(
    body: QueryRequest,
    user: asyncpg.Record = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """Read-only SQL console.

    No statement parsing or keyword blacklist — those are trivially bypassable.
    The guarantees come from the connection: the participant's own role (so they can
    only reach their own schemas) inside a read-only transaction with a timeout.
    """
    seat = await _seat(user['id'])
    conn = await _connect_as_seat(settings, seat)
    try:
        async with conn.transaction(readonly=True):
            # Fetch through a server-side cursor and stop at the limit, rather than
            # loading the whole result and slicing in Python. A careless SELECT
            # over a cartesian join used to stream millions of rows into the single
            # API process before the limit applied — enough to have it OOM-killed
            # and restart, taking everyone's requests down with it. One extra row
            # is fetched so the reader can still be told the result was truncated.
            # A cursor keeps arbitrary read-only statements (EXPLAIN, CTEs) working.
            cursor = await conn.cursor(body.sql)
            rows = await cursor.fetch(body.max_rows + 1)
    except asyncpg.PostgresError as exc:
        # The database's own message is the most useful teaching feedback there is.
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc))
    finally:
        await conn.close()

    truncated = len(rows) > body.max_rows
    limited = rows[: body.max_rows]
    return {
        'columns': list(limited[0].keys()) if limited else [],
        'rows': [{k: _jsonable(v) for k, v in r.items()} for r in limited],
        'row_count': len(limited),
        'truncated': truncated,
    }


def _jsonable(value: Any) -> Any:
    """asyncpg hands back geometry, dates and Decimals that json cannot encode."""
    import datetime
    import decimal
    import uuid as _uuid

    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, (datetime.date, datetime.datetime, datetime.time)):
        return value.isoformat()
    if isinstance(value, decimal.Decimal):
        return float(value)
    if isinstance(value, _uuid.UUID):
        return str(value)
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    if isinstance(value, dict):
        return {k: _jsonable(v) for k, v in value.items()}
    if isinstance(value, (bytes, bytearray, memoryview)):
        return f'<{len(value)} bytes>'
    return str(value)
