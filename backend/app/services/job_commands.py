"""From a job row to the command line of the tool that does the work.

Pure: no database, no subprocess. The worker calls it to run a job; the API calls
it with stand-in values to show a participant the same command in a form they can
run on their own machine (services/local_commands.py). One function for both is
the point — what the platform shows cannot drift from what the platform runs.
"""

import json
from pathlib import Path

import asyncpg

from app.config import Settings
from app.security import decrypt_secret
from app.services import tools


def build_command(settings: Settings, job: asyncpg.Record, seat: asyncpg.Record | None,
                  source: Path | None, out_dir: Path) -> tuple[list[str], Path | None]:
    """The command of a job and, where it writes one, the path of its output file."""
    params = job['params'] if isinstance(job['params'], dict) else json.loads(job['params'])
    kind = job['kind']

    db_host = settings.course_db_internal_host
    db_port = settings.course_db_internal_port
    db_name = settings.course_db_name

    if kind == 'ogr2ogr':
        if source is None:
            raise ValueError('No input file')
        fmt = params['output_format']
        ext = tools.OGR_OUTPUT_FORMATS[fmt]['ext']
        out_path = out_dir / f'{params.get("output_name", "converted")}{ext}'

        pg_dsn = None
        target_schema = params.get('to_postgis_schema')
        if fmt == 'PostgreSQL':
            if seat is None:
                raise ValueError('Writing to PostGIS requires a claimed course seat')
            if target_schema not in seat_schemas(seat):
                raise ValueError(f'Schema {target_schema!r} does not belong to your seat')
            password = decrypt_secret(settings, seat['db_password_enc'])
            pg_dsn = (
                f"PG:host={db_host} port={db_port} dbname={db_name} "
                f"user={seat['db_role']} password={password}"
            )

        cmd = tools.ogr2ogr_command(
            settings,
            source=source,
            output_format=fmt,
            output_path=out_path,
            source_srs=params.get('source_srs'),
            target_srs=params.get('target_srs'),
            layers=params.get('layers') or [],
            pg_dsn=pg_dsn,
            pg_schema=target_schema,
        )
        return cmd, (None if fmt == 'PostgreSQL' else out_path)

    if kind == 'ilivalidator':
        if source is None:
            raise ValueError('No transfer file selected')
        # The only job kind that needs no database and no seat: it checks a file
        # against a model, so a participant can validate before claiming a seat.
        log_path = out_dir / 'validation.log'
        return tools.ilivalidator_command(
            settings, source=source, log_path=log_path, models=params.get('models') or None
        ), log_path

    # --- ili2pg kinds all need a seat ---------------------------------
    if seat is None:
        raise ValueError('This job needs a claimed course seat')
    password = decrypt_secret(settings, seat['db_password_enc'])
    target_schema = params.get('target_schema') or params.get('source_schema')
    if target_schema not in seat_schemas(seat):
        raise ValueError(f'Schema {target_schema!r} does not belong to your seat')

    common = dict(
        db_host=db_host, db_port=db_port, db_name=db_name,
        db_user=seat['db_role'], db_password=password, db_schema=target_schema,
    )

    if kind == 'ili2pg_schemaimport':
        return tools.ili2pg_schemaimport_command(
            settings, model=params['model'], srs_code=params.get('srs_code', 2056), **common
        ), None

    if kind == 'ili2pg_import':
        if source is None:
            raise ValueError('No transfer file selected')
        return tools.ili2pg_import_command(
            settings, dataset=params['dataset'], source=source, **common
        ), None

    if kind == 'ili2pg_export':
        out_path = out_dir / params.get('output_name', 'export.xtf')
        return tools.ili2pg_export_command(
            settings, model=params['model'], dataset=params.get('dataset'),
            output=out_path, **common
        ), out_path

    raise ValueError(f'Unknown job kind: {kind}')


def seat_schemas(seat: asyncpg.Record) -> set[str]:
    pad = seat['seat_pad']
    no = seat['seat_no']
    return {f'{suffix}_{no:0{pad}d}' for suffix in seat['schema_suffixes']}
