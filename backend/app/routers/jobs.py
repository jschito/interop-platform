"""Uploads and conversion jobs (ogr2ogr, ili2pg)."""

import json
import shutil
import uuid
from pathlib import Path
from typing import Any, Literal

import asyncpg
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, ValidationError

from app.config import Settings, get_settings
from app.db import app_pool
from app.schemas import (
    Ili2pgExportRequest,
    Ili2pgImportRequest,
    Ili2pgSchemaImportRequest,
    Ili2pyDiagramRequest,
    JobOut,
    Ogr2OgrRequest,
    UploadOut,
    ValidationRequest,
)
from app.security import current_user
from app.services import local_commands
from app.services.tools import OGR_OUTPUT_FORMATS

router = APIRouter(prefix='/api/v1', tags=['jobs'])

# Read in slices so a large upload never sits in memory in full.
CHUNK = 1024 * 1024


def _job_out(row: asyncpg.Record) -> JobOut:
    params = row['params'] if isinstance(row['params'], dict) else json.loads(row['params'])
    return JobOut(
        id=str(row['id']),
        kind=row['kind'],
        status=row['status'],
        params=params,
        log=row['log'],
        error=row['error'],
        # The filesystem path is internal; the client downloads via /jobs/{id}/output.
        output_path='available' if row['output_path'] else None,
        created_at=row['created_at'],
        started_at=row['started_at'],
        finished_at=row['finished_at'],
    )


async def _active_seat_id(user_id) -> str | None:
    return await app_pool().fetchval(
        'SELECT s.id FROM seat s JOIN course c ON c.id = s.course_id '
        'WHERE s.claimed_by = $1 ORDER BY c.starts_on DESC LIMIT 1',
        user_id,
    )


async def _enqueue(user: asyncpg.Record, kind: str, params: dict) -> JobOut:
    seat_id = await _active_seat_id(user['id'])
    row = await app_pool().fetchrow(
        'INSERT INTO job (user_id, seat_id, kind, params) VALUES ($1,$2,$3,$4) RETURNING *',
        user['id'], seat_id, kind, json.dumps(params),
    )
    return _job_out(row)


@router.get('/formats')
async def output_formats() -> list[dict]:
    """Drives the format dropdown in the UI."""
    return [{'code': code, **meta} for code, meta in OGR_OUTPUT_FORMATS.items()]


# -------------------------------------------------------------- uploads


@router.post('/uploads', response_model=UploadOut, status_code=status.HTTP_201_CREATED)
async def upload_file(
    file: UploadFile = File(...),
    user: asyncpg.Record = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> UploadOut:
    upload_id = uuid.uuid4()
    dest_dir = Path(settings.data_dir) / 'uploads' / str(user['id'])
    dest_dir.mkdir(parents=True, exist_ok=True)
    # The client's filename is kept only as metadata; the stored name is our own id,
    # so a crafted name cannot traverse out of the upload directory.
    suffix = Path(file.filename or '').suffix[:16]
    dest = dest_dir / f'{upload_id}{suffix}'

    limit = settings.max_upload_mb * 1024 * 1024
    written = 0
    try:
        with dest.open('wb') as fh:
            while chunk := await file.read(CHUNK):
                written += len(chunk)
                if written > limit:
                    raise HTTPException(
                        status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        f'File exceeds the {settings.max_upload_mb} MB limit',
                    )
                fh.write(chunk)
    except Exception:
        dest.unlink(missing_ok=True)
        raise

    row = await app_pool().fetchrow(
        'INSERT INTO upload (id, user_id, original_name, stored_path, size_bytes, content_type) '
        'VALUES ($1,$2,$3,$4,$5,$6) RETURNING *',
        upload_id, user['id'], file.filename or 'unnamed',
        str(dest), written, file.content_type or '',
    )
    return UploadOut(
        id=str(row['id']),
        original_name=row['original_name'],
        size_bytes=row['size_bytes'],
        created_at=row['created_at'],
    )


@router.get('/uploads', response_model=list[UploadOut])
async def list_uploads(user: asyncpg.Record = Depends(current_user)) -> list[UploadOut]:
    rows = await app_pool().fetch(
        'SELECT * FROM upload WHERE user_id = $1 ORDER BY created_at DESC LIMIT 100',
        user['id'],
    )
    return [
        UploadOut(
            id=str(r['id']),
            original_name=r['original_name'],
            size_bytes=r['size_bytes'],
            created_at=r['created_at'],
        )
        for r in rows
    ]


# ------------------------------------------------------------ materials


@router.get('/materials')
async def list_materials(
    _: asyncpg.Record = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> list[dict]:
    """The shipped ISOS/KGS models and transfer files (read-only mount of shared_data/)."""
    base = Path(settings.course_material_dir)
    if not base.is_dir():
        return []
    out = []
    for path in sorted(base.rglob('*')):
        if path.is_file() and path.suffix.lower() in {'.xtf', '.xml', '.ili'}:
            out.append({
                'key': str(path.relative_to(base)).replace('\\', '/'),
                'name': path.name,
                'size_bytes': path.stat().st_size,
                'kind': path.suffix.lower().lstrip('.'),
            })
    return out


# ---------------------------------------------------------------- jobs


@router.post('/jobs/ogr2ogr', response_model=JobOut, status_code=status.HTTP_202_ACCEPTED)
async def create_ogr2ogr_job(
    body: Ogr2OgrRequest,
    user: asyncpg.Record = Depends(current_user),
) -> JobOut:
    if body.output_format not in OGR_OUTPUT_FORMATS:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, 'Unsupported output format')
    owns = await app_pool().fetchval(
        'SELECT 1 FROM upload WHERE id = $1 AND user_id = $2', body.upload_id, user['id']
    )
    if not owns:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Upload not found')
    return await _enqueue(user, 'ogr2ogr', body.model_dump())


@router.post('/jobs/ili2pg/schema', response_model=JobOut,
             status_code=status.HTTP_202_ACCEPTED)
async def create_schemaimport_job(
    body: Ili2pgSchemaImportRequest,
    user: asyncpg.Record = Depends(current_user),
) -> JobOut:
    return await _enqueue(user, 'ili2pg_schemaimport', body.model_dump())


@router.post('/jobs/ili2pg/import', response_model=JobOut,
             status_code=status.HTTP_202_ACCEPTED)
async def create_import_job(
    body: Ili2pgImportRequest,
    user: asyncpg.Record = Depends(current_user),
) -> JobOut:
    if not body.upload_id and not body.material_key:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            'Select either an uploaded file or one of the course datasets',
        )
    if body.upload_id:
        owns = await app_pool().fetchval(
            'SELECT 1 FROM upload WHERE id = $1 AND user_id = $2', body.upload_id, user['id']
        )
        if not owns:
            raise HTTPException(status.HTTP_404_NOT_FOUND, 'Upload not found')
    return await _enqueue(user, 'ili2pg_import', body.model_dump())


@router.post('/jobs/ili2py/diagram', response_model=JobOut,
             status_code=status.HTTP_202_ACCEPTED)
async def create_diagram_job(
    body: Ili2pyDiagramRequest,
    user: asyncpg.Record = Depends(current_user),
) -> JobOut:
    """Render an INTERLIS model as a UML class diagram. Needs no seat: it works on
    the .ili file, not the database."""
    if not body.upload_id and not body.material_key:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, 'Select an uploaded model or a course model file',
        )
    if body.upload_id:
        row = await app_pool().fetchrow(
            'SELECT original_name FROM upload WHERE id = $1 AND user_id = $2',
            body.upload_id, user['id'],
        )
        if row is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, 'Upload not found')
        if Path(row['original_name']).suffix.lower() != '.ili':
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST, 'A model diagram needs an INTERLIS model file (.ili)',
            )
    return await _enqueue(user, 'ili2py_diagram', body.model_dump())


@router.post('/jobs/ili2pg/export', response_model=JobOut,
             status_code=status.HTTP_202_ACCEPTED)
async def create_export_job(
    body: Ili2pgExportRequest,
    user: asyncpg.Record = Depends(current_user),
) -> JobOut:
    return await _enqueue(user, 'ili2pg_export', body.model_dump())


@router.get('/jobs', response_model=list[JobOut])
async def list_jobs(user: asyncpg.Record = Depends(current_user)) -> list[JobOut]:
    rows = await app_pool().fetch(
        'SELECT * FROM job WHERE user_id = $1 ORDER BY created_at DESC LIMIT 50', user['id']
    )
    return [_job_out(r) for r in rows]


@router.get('/jobs/{job_id}', response_model=JobOut)
async def get_job(job_id: str, user: asyncpg.Record = Depends(current_user)) -> JobOut:
    row = await app_pool().fetchrow(
        'SELECT * FROM job WHERE id = $1 AND user_id = $2', job_id, user['id']
    )
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Job not found')
    return _job_out(row)


# ------------------------------------------------- the command behind a job
#
# The services are front ends over ogr2ogr, ili2pg and ilivalidator. These two
# routes show the command a job stands for in a form the participant can run on
# their own machine — see services/local_commands.py for the why and the how.


class LocalCommandRequest(BaseModel):
    """The form of a page as it stands, before any job exists."""

    kind: Literal['ogr2ogr', 'ili2pg_schemaimport', 'ili2pg_import', 'ili2pg_export',
                  'ilivalidator']
    params: dict[str, Any] = Field(default_factory=dict)
    # Name of a file chosen in the browser but not uploaded yet.
    file_name: str | None = Field(default=None, max_length=255)


# The same request models the job routes use, so a preview accepts exactly what
# a job would — a model name or a layer that could be read as an option is
# refused here as it is there.
_LOCAL_COMMAND_MODELS: dict[str, type[BaseModel]] = {
    'ogr2ogr': Ogr2OgrRequest,
    'ili2pg_schemaimport': Ili2pgSchemaImportRequest,
    'ili2pg_import': Ili2pgImportRequest,
    'ili2pg_export': Ili2pgExportRequest,
    'ilivalidator': ValidationRequest,
}

_SEAT_FOR_COMMAND = (
    'SELECT s.db_role, s.seat_no, c.seat_pad, c.schema_suffixes '
    'FROM seat s JOIN course c ON c.id = s.course_id '
)


async def _seat_for_command(user_id, seat_id=None) -> asyncpg.Record | None:
    """The seat whose schemas and role appear in the command — never its password."""
    pool = app_pool()
    if seat_id:
        return await pool.fetchrow(_SEAT_FOR_COMMAND + 'WHERE s.id = $1', seat_id)
    return await pool.fetchrow(
        _SEAT_FOR_COMMAND + 'WHERE s.claimed_by = $1 ORDER BY c.starts_on DESC LIMIT 1',
        user_id,
    )


async def _file_name_for_command(user_id, params: dict[str, Any], fallback: str | None,
                                 ) -> str | None:
    """What the participant calls the file: the upload's original name, or the
    name of the course dataset. Never the path it is stored under."""
    upload_id = params.get('upload_id')
    if upload_id:
        try:
            name = await app_pool().fetchval(
                'SELECT original_name FROM upload WHERE id = $1 AND user_id = $2',
                upload_id, user_id,
            )
        except asyncpg.DataError:
            name = None  # not an id at all
        if name:
            return name
    return params.get('material_key') or fallback


@router.post('/local-command')
async def preview_local_command(
    body: LocalCommandRequest,
    user: asyncpg.Record = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """The command the form would run, as the participant could run it locally.

    Nothing is executed and nothing is stored. A form that is not filled in far
    enough to make a command answers 400 with the reason.
    """
    params = dict(body.params)
    if body.kind == 'ogr2ogr':
        # A preview is wanted before a file is uploaded; the job route is not.
        params.setdefault('upload_id', '')
    try:
        params = _LOCAL_COMMAND_MODELS[body.kind].model_validate(params).model_dump()
    except ValidationError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, exc.errors()[0]['msg']) from exc
    try:
        return local_commands.local_command(
            settings, body.kind, params,
            await _seat_for_command(user['id']),
            await _file_name_for_command(user['id'], params, body.file_name),
        )
    except ValueError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc


@router.get('/jobs/{job_id}/local-command')
async def job_local_command(
    job_id: str,
    user: asyncpg.Record = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """The command a job of the caller stood for, as they could run it locally."""
    try:
        row = await app_pool().fetchrow(
            'SELECT kind, params, seat_id FROM job WHERE id = $1 AND user_id = $2',
            job_id, user['id'],
        )
    except asyncpg.DataError:
        row = None
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Job not found')
    if row['kind'] not in local_commands.SUPPORTED_KINDS:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'This job has no local equivalent')
    params = row['params'] if isinstance(row['params'], dict) else json.loads(row['params'])
    try:
        return local_commands.local_command(
            settings, row['kind'], params,
            await _seat_for_command(user['id'], row['seat_id']),
            await _file_name_for_command(user['id'], params, None),
        )
    except ValueError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc


@router.get('/jobs/{job_id}/output')
async def download_output(
    job_id: str, user: asyncpg.Record = Depends(current_user)
) -> FileResponse:
    row = await app_pool().fetchrow(
        'SELECT output_path FROM job WHERE id = $1 AND user_id = $2', job_id, user['id']
    )
    if row is None or not row['output_path']:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'No output for this job')
    path = Path(row['output_path'])
    if not path.exists():
        raise HTTPException(status.HTTP_410_GONE, 'Output has been removed by the retention policy')
    return FileResponse(path, filename=path.name)


@router.delete('/jobs/{job_id}', status_code=status.HTTP_204_NO_CONTENT)
async def delete_job(job_id: str, user: asyncpg.Record = Depends(current_user)) -> None:
    row = await app_pool().fetchrow(
        'SELECT output_path FROM job WHERE id = $1 AND user_id = $2', job_id, user['id']
    )
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Job not found')
    if row['output_path']:
        parent = Path(row['output_path']).parent
        if parent.is_dir() and parent.parent.name == 'outputs':
            shutil.rmtree(parent, ignore_errors=True)
    await app_pool().execute('DELETE FROM job WHERE id = $1', job_id)
