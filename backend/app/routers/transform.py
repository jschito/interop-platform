"""Semantic transformation: UMLT mappings behind an mdWFS interface.

Two faces on the same thing.

`/api/v1/mdwfs/{setup}` is the service as the literature describes it — KVP and
XML, the operations GetCapabilities, DescribeFeatureType and DoTransform, and an
ordinary WFS per result. It is what a student can address with curl, and what
the page shows request by request.

`/api/v1/transform/…` is what the page needs beyond that and what no OGC
interface has a place for: setting a workspace up, checking a mapping while it
is being drawn, the function catalogue, the report of a run.

Everything slow is a job in the worker (app/services/umlt_jobs.py). This module
only enqueues, and reads what a job left in its output directory. A set-up and a
result are addressed by their job id, and every route checks that the job is
the caller's own — staff may read, nobody else.
"""

from __future__ import annotations

import asyncio
import json
import uuid
from pathlib import Path
from typing import Any

import asyncpg
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import FileResponse

from app.config import Settings, get_settings
from app.db import app_pool
from app.schemas import (InterlisToOgrRequest, JobOut, OgrToInterlisRequest, UmltCheckRequest,
                         UmltSetupRequest)
from app.security import current_user
from app.services import mddtwr_jobs, tools, umlt_jobs
from app.services.umlt import check, functions, mdwfs, store, syntax, wfs, xmi

router = APIRouter(prefix='/api/v1', tags=['semantic transformation'])

XML = 'text/xml; charset=utf-8'
MAX_REQUEST_BYTES = 2 * 1024 * 1024


def _is_staff(user: asyncpg.Record) -> bool:
    return user['role'] in ('admin', 'instructor')


def _job_out(row: asyncpg.Record) -> JobOut:
    params = row['params'] if isinstance(row['params'], dict) else json.loads(row['params'])
    # The mapping text can be long and is served by the result routes; the job
    # list does not need to carry it on every poll.
    params = {k: v for k, v in params.items() if k != 'umlt'}
    return JobOut(
        id=str(row['id']), kind=row['kind'], status=row['status'], params=params,
        log=row['log'], error=row['error'],
        output_path='available' if row['output_path'] else None,
        created_at=row['created_at'], started_at=row['started_at'],
        finished_at=row['finished_at'],
    )


async def _job(job_id: str, kind: str, user: asyncpg.Record, *, owner_only: bool = False) -> asyncpg.Record:
    """A job of the given kind that the caller may see — or a 404, never a 403:
    whether somebody else's job exists is not the caller's business."""
    try:
        parsed = uuid.UUID(job_id)
    except ValueError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Not found')
    row = await app_pool().fetchrow('SELECT * FROM job WHERE id = $1 AND kind = $2', parsed, kind)
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Not found')
    if row['user_id'] != user['id'] and (owner_only or not _is_staff(user)):
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Not found')
    return row


def _dir(settings: Settings, row: asyncpg.Record) -> Path:
    # Built from the id the database returned, not from the request path.
    return Path(settings.data_dir) / 'outputs' / str(row['id'])


def _read_json(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except FileNotFoundError:
        raise HTTPException(status.HTTP_410_GONE, 'Removed by the retention policy')


async def _setup(job_id: str, user: asyncpg.Record, settings: Settings, *,
                 owner_only: bool = False) -> tuple[asyncpg.Record, Path, dict[str, Any], dict[str, Any]]:
    """A finished set-up: its job, its directory, its summary and its two models."""
    row = await _job(job_id, 'umlt_setup', user, owner_only=owner_only)
    if row['status'] != 'succeeded':
        raise HTTPException(status.HTTP_409_CONFLICT, 'The set-up has not finished successfully')
    directory = _dir(settings, row)
    return (row, directory, _read_json(directory / umlt_jobs.SETUP_FILE),
            _read_json(directory / umlt_jobs.MODELS_FILE))


async def _throttle(user: asyncpg.Record, settings: Settings) -> None:
    recent = await app_pool().fetchval(
        "SELECT count(*) FROM job WHERE user_id = $1 AND kind IN "
        "('umlt_setup', 'umlt_transform', 'ogr_to_interlis', 'interlis_to_ogr') "
        "AND created_at > now() - interval '1 hour'",
        user['id'],
    )
    if recent >= settings.transform_max_per_hour:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            f'More than {settings.transform_max_per_hour} transformation jobs in one hour. '
            'Please wait a moment.',
        )


async def _enqueue(user: asyncpg.Record, kind: str, params: dict) -> asyncpg.Record:
    seat_id = await app_pool().fetchval(
        'SELECT s.id FROM seat s JOIN course c ON c.id = s.course_id '
        'WHERE s.claimed_by = $1 ORDER BY c.starts_on DESC LIMIT 1',
        user['id'],
    )
    return await app_pool().fetchrow(
        'INSERT INTO job (user_id, seat_id, kind, params) VALUES ($1,$2,$3,$4) RETURNING *',
        user['id'], seat_id, kind, json.dumps(params),
    )


def _endpoints(settings: Settings, setup_id: str) -> tuple[str, str]:
    base = f'{settings.public_base_url.rstrip("/")}/api/v1'
    return f'{base}/mdwfs/{setup_id}', f'{base}/transform'


def _result_entry(settings: Settings, setup_id: str, job_id: str, name: str,
                  title: str | None = None) -> dict[str, Any]:
    endpoint, transform = _endpoints(settings, setup_id)
    return {
        'id': job_id, 'name': name, 'title': title,
        'wfs_endpoint': f'{endpoint}/results/{job_id}/wfs',
        'mapping_url': f'{transform}/results/{job_id}/files/{umlt_jobs.MAPPING_XMI}',
    }


# ------------------------------------------------------------------ set-up


async def _check_ref(ref: Any, user: asyncpg.Record, settings: Settings, suffixes: set[str],
                     what: str) -> None:
    """Refuse a file reference the worker would only fail on later.

    For an upload this is also the ownership check: the worker resolves an
    upload by id alone.
    """
    if ref.job_id:
        # The transfer file of the caller's own ogr_to_interlis job (full MDDTWR).
        try:
            parsed = uuid.UUID(ref.job_id)
        except ValueError:
            raise HTTPException(status.HTTP_404_NOT_FOUND, f'{what}: conversion not found')
        row = await app_pool().fetchrow(
            "SELECT output_path FROM job WHERE id = $1 AND user_id = $2 AND kind = 'ogr_to_interlis' "
            "AND status = 'succeeded'", parsed, user['id'],
        )
        if row is None or not row['output_path']:
            raise HTTPException(status.HTTP_404_NOT_FOUND, f'{what}: conversion not found')
        name = Path(row['output_path']).name
    elif ref.upload_id:
        row = await app_pool().fetchrow(
            'SELECT original_name FROM upload WHERE id = $1 AND user_id = $2',
            ref.upload_id, user['id'],
        )
        if row is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, f'{what}: upload not found')
        name = row['original_name']
    else:
        base = Path(settings.course_material_dir).resolve()
        candidate = (base / ref.material_key).resolve()
        if not candidate.is_relative_to(base) or not candidate.is_file():
            raise HTTPException(status.HTTP_404_NOT_FOUND, f'{what}: course file not found')
        name = candidate.name
    if Path(name).suffix.lower() not in suffixes:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f'{what}: expected a file of type {", ".join(sorted(suffixes))}',
        )


@router.post('/jobs/umlt/setup', response_model=JobOut, status_code=status.HTTP_202_ACCEPTED)
async def create_setup(
    body: UmltSetupRequest,
    user: asyncpg.Record = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> JobOut:
    """Compile the source and the target model and load the source data."""
    await _check_ref(body.source_model, user, settings, umlt_jobs.MODEL_SUFFIXES, 'Source model')
    await _check_ref(body.target_model, user, settings, umlt_jobs.MODEL_SUFFIXES, 'Target model')
    await _check_ref(body.source_data, user, settings, umlt_jobs.DATA_SUFFIXES, 'Source data')
    await _throttle(user, settings)
    return _job_out(await _enqueue(user, 'umlt_setup', body.model_dump()))


@router.get('/transform/setups/{setup_id}')
async def get_setup(
    setup_id: str,
    user: asyncpg.Record = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """The two compiled models and the state of the loaded source data."""
    row, _, setup, models = await _setup(setup_id, user, settings)
    endpoint, _ = _endpoints(settings, str(row['id']))
    return {'id': str(row['id']), 'created_at': row['created_at'], 'setup': setup,
            'source': models['source'], 'target': models['target'], 'endpoint': endpoint}


@router.get('/transform/setups/{setup_id}/files/{name}')
async def download_setup_file(
    setup_id: str, name: str,
    user: asyncpg.Record = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> FileResponse:
    row = await _job(setup_id, 'umlt_setup', user)
    if name in umlt_jobs.SETUP_MODEL_FILES:
        # The models of the set-up (fixed names, the caller's own job): what the
        # model viewer shows. No new way to reach a file: only these two copies.
        path = _dir(settings, row) / umlt_jobs.SETUP_MODEL_FILES[name]
        media = 'text/plain'
    elif name in umlt_jobs.SETUP_DOWNLOADS:
        path = _dir(settings, row) / name
        media = umlt_jobs.SETUP_DOWNLOADS[name]
    else:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Not found')
    if not path.is_file():
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Not found')
    return FileResponse(path, filename=name, media_type=media)


# ------------------------------------------------------------------- check


def _parse_any(body: UmltCheckRequest) -> syntax.Mapping:
    if body.umlt is not None:
        return syntax.parse(body.umlt)
    if body.xmi is not None:
        return xmi.parse(body.xmi)
    return syntax.from_json(body.mapping or {})


@router.post('/transform/check')
async def check_mapping(
    body: UmltCheckRequest,
    user: asyncpg.Record = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """Check a mapping against the two models, and translate it between its forms.

    Never fails on a bad mapping: a mapping with a mistake in it is the normal
    state of a mapping being written, and the answer says what the mistake is.
    """
    row, _, _, models = await _setup(body.setup_job_id, user, settings)
    try:
        mapping = _parse_any(body)
    except syntax.UmltSyntaxError as exc:
        return {'ok': False, 'syntax_error': True, 'diagnostics': [exc.as_dict()],
                'coverage': None, 'umlt': body.umlt, 'mapping': None, 'graphical': False,
                'xmi': None, 'do_transform': None}

    plan = check.analyze(mapping, models['source'], models['target'])
    text = syntax.to_hutn(mapping)
    document = xmi.to_xmi(mapping)
    endpoint, _ = _endpoints(settings, str(row['id']))
    request_document = mdwfs.do_transform_request(
        endpoint, models['source'], models['target'], document, name=body.name or mapping.name)
    # The diagram shows one box per pin; see syntax.normalize for when it cannot.
    graphical = syntax.normalize(mapping)
    return {
        'ok': plan.ok,
        'syntax_error': False,
        'diagnostics': [d.as_dict() for d in plan.diagnostics],
        'coverage': plan.coverage,
        'umlt': text,
        'mapping': mapping.to_json() if graphical else None,
        'graphical': graphical,
        'xmi': document,
        'do_transform': request_document,
    }


@router.get('/transform/functions')
async def function_catalogue(_: asyncpg.Record = Depends(current_user)) -> list[dict[str, Any]]:
    return functions.catalogue()


# ---------------------------------------------------------------- examples


def _examples(settings: Settings) -> list[dict[str, Any]]:
    path = Path(settings.course_material_dir) / 'umlt' / 'examples.json'
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (FileNotFoundError, json.JSONDecodeError):
        return []


@router.get('/transform/examples')
async def list_examples(
    user: asyncpg.Record = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> list[dict[str, Any]]:
    """Ready-made starting points. Entries marked staff_only are solutions of
    exercises and are not even listed for participants."""
    staff = _is_staff(user)
    return [
        {k: v for k, v in example.items() if k != 'mapping'} | {'has_mapping': bool(example.get('mapping'))}
        for example in _examples(settings)
        if staff or not example.get('staff_only')
    ]


@router.get('/transform/examples/{key}/mapping')
async def example_mapping(
    key: str,
    user: asyncpg.Record = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> dict[str, str]:
    example = next((e for e in _examples(settings) if e.get('key') == key), None)
    if example is None or (example.get('staff_only') and not _is_staff(user)):
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Not found')
    if not example.get('mapping'):
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'This example has no mapping')
    base = Path(settings.course_material_dir).resolve()
    path = (base / example['mapping']).resolve()
    if not path.is_relative_to(base) or not path.is_file():
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Not found')
    return {'umlt': path.read_text(encoding='utf-8')}


# ----------------------------------------------------------------- results


async def _result(job_id: str, user: asyncpg.Record) -> asyncpg.Record:
    return await _job(job_id, 'umlt_transform', user)


@router.get('/transform/results')
async def list_results(
    setup_id: str | None = None,
    user: asyncpg.Record = Depends(current_user),
) -> list[dict[str, Any]]:
    rows = await app_pool().fetch(
        "SELECT id, status, error, created_at, finished_at, params->>'name' AS name, "
        "       params->>'setup_job_id' AS setup_job_id "
        "  FROM job WHERE user_id = $1 AND kind = 'umlt_transform' "
        "   AND ($2::text IS NULL OR params->>'setup_job_id' = $2) "
        ' ORDER BY created_at DESC LIMIT 50',
        user['id'], setup_id,
    )
    return [{'id': str(r['id']), 'status': r['status'], 'error': r['error'], 'name': r['name'],
             'setup_job_id': r['setup_job_id'], 'created_at': r['created_at'],
             'finished_at': r['finished_at']} for r in rows]


@router.get('/transform/results/{job_id}')
async def get_result(
    job_id: str,
    user: asyncpg.Record = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """The report of one transformation: what was read, written, lost, and whether
    the result validates against the target model."""
    row = await _result(job_id, user)
    if row['status'] != 'succeeded':
        raise HTTPException(status.HTTP_409_CONFLICT, 'The transformation has not finished successfully')
    report = _read_json(_dir(settings, row) / umlt_jobs.REPORT_FILE)
    endpoint, _ = _endpoints(settings, report['setup_job_id'])
    report['id'] = str(row['id'])
    report['wfs_endpoint'] = f'{endpoint}/results/{row["id"]}/wfs'
    return report


@router.get('/transform/results/{job_id}/files/{name}')
async def download_result_file(
    job_id: str, name: str,
    user: asyncpg.Record = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> FileResponse:
    row = await _result(job_id, user)
    if name not in umlt_jobs.RESULT_DOWNLOADS:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Not found')
    path = _dir(settings, row) / name
    if not path.is_file():
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Not found')
    return FileResponse(path, filename=name, media_type=umlt_jobs.RESULT_DOWNLOADS[name])


# ------------------------------------------------------------------- mdWFS


def _xml(body: str, status_code: int = 200, headers: dict[str, str] | None = None) -> Response:
    return Response(content=body, media_type=XML, status_code=status_code, headers=headers)


def _mdwfs_error(error: mdwfs.MdwfsError) -> Response:
    # An OGC service reports a refused request as an ExceptionReport document.
    return _xml(mdwfs.exception_report(error), error.status)


async def _published(setup_id: str, user_id: Any) -> list[asyncpg.Record]:
    return await app_pool().fetch(
        "SELECT id, params->>'name' AS name, params->>'title' AS title FROM job "
        " WHERE user_id = $1 AND kind = 'umlt_transform' AND status = 'succeeded' "
        "   AND params->>'setup_job_id' = $2 AND COALESCE(params->>'publish', 'true') = 'true' "
        ' ORDER BY created_at',
        user_id, setup_id,
    )


@router.get('/mdwfs/{setup_id}')
async def mdwfs_get(
    setup_id: str,
    request: Request,
    user: asyncpg.Record = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> Response:
    """mdWFS, KVP binding: GetCapabilities and DescribeFeatureType."""
    row, directory, _, models = await _setup(setup_id, user, settings)
    params = {k.upper(): v for k, v in request.query_params.items()}
    endpoint, _ = _endpoints(settings, str(row['id']))
    try:
        if (params.get('SERVICE') or '').upper() != 'MDWFS':
            raise mdwfs.MdwfsError(
                'InvalidParameterValue',
                'SERVICE must be MDWFS. The plain WFS of the source data is at '
                f'{endpoint}/source/wfs, that of a result at {endpoint}/results/<id>/wfs', 'SERVICE')
        operation = (params.get('REQUEST') or '').lower()
        if operation == 'getcapabilities':
            results = [_result_entry(settings, str(row['id']), str(r['id']), r['name'] or 'result',
                                     r['title'])
                       for r in await _published(str(row['id']), row['user_id'])]
            return _xml(mdwfs.capabilities(endpoint, models['source'], models['target'],
                                           f'{endpoint}/source/wfs', results))
        if operation == 'describefeaturetype':
            name = params.get('TYPENAME') or params.get('TYPENAMES') or ''
            side = next((s for s in ('source', 'target') if models[s]['name'] == name), None)
            if side is None:
                raise mdwfs.MdwfsError(
                    'InvalidParameterValue',
                    f'TYPENAME must be {models["source"]["name"]} or {models["target"]["name"]}',
                    'TYPENAME')
            if (params.get('OUTPUTFORMAT') or 'XMLSCHEMA').upper() != 'XMI':
                raise mdwfs.MdwfsError(
                    'InvalidParameterValue',
                    'A conceptual schema is delivered as OUTPUTFORMAT=XMI. For the XML schema of '
                    'the feature types, ask the plain WFS', 'OUTPUTFORMAT')
            path = directory / f'{side}.xmi'
            if not path.is_file():
                raise mdwfs.MdwfsError('NoApplicableCode',
                                       'ili2c could not render this model as XMI', status=404)
            return Response(content=path.read_bytes(), media_type=XML)
        if operation == 'dotransform':
            raise mdwfs.MdwfsError('OperationNotSupported',
                                   'DoTransform is a POST with an mdwfs:DoTransform document',
                                   'REQUEST', status=405)
        raise mdwfs.MdwfsError('OperationNotSupported',
                               'REQUEST must be GetCapabilities, DescribeFeatureType or DoTransform',
                               'REQUEST')
    except mdwfs.MdwfsError as error:
        return _mdwfs_error(error)


@router.post('/mdwfs/{setup_id}')
async def mdwfs_do_transform(
    setup_id: str,
    request: Request,
    user: asyncpg.Record = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> Response:
    """mdWFS DoTransform: carry out a semantic transformation.

    Answers at once with the description of the result, including the address
    of the WFS that will serve it; the transformation itself runs as a job whose
    id is the `handle` of the response (and the X-Job-Id header).
    """
    # Only the owner transforms: the job runs as the caller, on the caller's quota.
    row, _, _, models = await _setup(setup_id, user, settings, owner_only=True)
    endpoint, _ = _endpoints(settings, str(row['id']))
    try:
        length = int(request.headers.get('content-length') or 0)
        if length > MAX_REQUEST_BYTES:
            raise mdwfs.MdwfsError('InvalidRequest', 'The request document is too large', status=413)
        document = await request.body()
        if len(document) > MAX_REQUEST_BYTES:
            raise mdwfs.MdwfsError('InvalidRequest', 'The request document is too large', status=413)
        mapping, wanted = mdwfs.parse_do_transform(document, models['source'], models['target'])

        plan = check.analyze(mapping, models['source'], models['target'])
        if not plan.ok:
            errors = [d for d in plan.diagnostics if d.severity == 'error']
            listing = '; '.join(
                ' '.join(p for p in (d.action, d.target) if p) + ': ' + d.message for d in errors[:8])
            raise mdwfs.MdwfsError(
                'InvalidParameterValue',
                f'The mapping rules do not fit the two schemas ({len(errors)} errors): {listing}',
                'MappingRules')
    except mdwfs.MdwfsError as error:
        return _mdwfs_error(error)

    await _throttle(user, settings)
    job = await _enqueue(user, 'umlt_transform', {
        'setup_job_id': str(row['id']),
        'umlt': syntax.to_hutn(mapping),
        'name': wanted['name'], 'title': wanted['title'],
        'publish': 'true' if wanted['publish'] else 'false',
    })
    entry = _result_entry(settings, str(row['id']), str(job['id']), wanted['name'], wanted['title'])
    return _xml(mdwfs.do_transform_response(endpoint, models['source'], models['target'], entry),
                status.HTTP_202_ACCEPTED, {'X-Job-Id': str(job['id'])})


def _serve_wfs(store_path: Path, model: dict[str, Any], *, title: str, endpoint: str, srid: int,
               query: dict[str, str]) -> tuple[str, str]:
    opened = store.Store(store_path, model)
    try:
        service = wfs.ResultWfs(opened, model, title=title, endpoint=endpoint, srid=srid)
        return service.handle(query)
    finally:
        opened.close()


async def _wfs_response(store_path: Path, model: dict[str, Any], *, title: str, endpoint: str,
                        srid: int, request: Request) -> Response:
    if not store_path.is_file():
        raise HTTPException(status.HTTP_410_GONE, 'Removed by the retention policy')
    try:
        # SQLite and geometry encoding are blocking work; keep them off the event loop.
        body, media = await asyncio.to_thread(
            _serve_wfs, store_path, model, title=title, endpoint=endpoint, srid=srid,
            query=dict(request.query_params))
    except wfs.WfsError as error:
        return _xml(wfs.exception_report(error), error.status)
    except store.StoreError:
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, 'The data store cannot be read')
    return Response(content=body, media_type=media)


@router.get('/mdwfs/{setup_id}/source/wfs')
async def source_wfs(
    setup_id: str,
    request: Request,
    user: asyncpg.Record = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> Response:
    """The source data as an ordinary WFS — the service an mdWFS is built on."""
    row, directory, setup, models = await _setup(setup_id, user, settings)
    endpoint, _ = _endpoints(settings, str(row['id']))
    return await _wfs_response(
        directory / umlt_jobs.SOURCE_STORE, models['source'],
        title=f'{models["source"]["name"]} (source data)', endpoint=f'{endpoint}/source/wfs',
        srid=int(setup.get('srs_code') or 2056), request=request)


@router.get('/mdwfs/{setup_id}/results/{job_id}/wfs')
async def result_wfs(
    setup_id: str, job_id: str,
    request: Request,
    user: asyncpg.Record = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> Response:
    """The WFS a DoTransform created: the transformed data, and nothing about
    where they came from."""
    row, _, setup, models = await _setup(setup_id, user, settings)
    result = await _result(job_id, user)
    params = result['params'] if isinstance(result['params'], dict) else json.loads(result['params'])
    if params.get('setup_job_id') != str(row['id']):
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Not found')
    endpoint, _ = _endpoints(settings, str(row['id']))
    if result['status'] != 'succeeded':
        return _xml(wfs.exception_report(wfs.WfsError(
            'NoApplicableCode',
            f'This WFS is not available yet: the transformation is {result["status"]}',
            status=409)), 409)
    return await _wfs_response(
        _dir(settings, result) / umlt_jobs.TARGET_STORE, models['target'],
        title=params.get('title') or params.get('name') or models['target']['name'],
        endpoint=f'{endpoint}/results/{result["id"]}/wfs',
        srid=int(setup.get('srs_code') or 2056), request=request)


# ============================================================ full MDDTWR
#
# The two ends of the chain (services/mddtwr_jobs.py). The middle is the
# semantic transformation above, unchanged: its set-up takes the transfer
# file of an ogr_to_interlis job as source data ({"job_id": ...}).


def _mddtwr_examples(settings: Settings) -> list[dict[str, Any]]:
    path = Path(settings.course_material_dir) / 'mddtwr' / 'examples.json'
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (FileNotFoundError, json.JSONDecodeError):
        return []


@router.get('/mddtwr/examples')
async def list_mddtwr_examples(
    _: asyncpg.Record = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> list[dict[str, Any]]:
    """Complete starting points: original dataset, both models, import rules, mapping."""
    base = Path(settings.course_material_dir).resolve()
    out = []
    for example in _mddtwr_examples(settings):
        mapping = (base / example.get('mapping', '')).resolve()
        if not mapping.is_relative_to(base) or not mapping.is_file():
            continue
        out.append({k: v for k, v in example.items() if k != 'mapping'}
                   | {'umlt': mapping.read_text(encoding='utf-8')})
    return out


@router.post('/jobs/mddtwr/import', response_model=JobOut, status_code=status.HTTP_202_ACCEPTED)
async def create_import(
    body: OgrToInterlisRequest,
    user: asyncpg.Record = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> JobOut:
    """Element D, reading: the original dataset as a transfer file of the source model."""
    if body.original_data.job_id or body.source_model.job_id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, 'Expected an uploaded or a course file')
    await _check_ref(body.source_model, user, settings, umlt_jobs.MODEL_SUFFIXES, 'Source model')
    await _check_ref(body.original_data, user, settings, mddtwr_jobs.DATA_SUFFIXES, 'Original dataset')
    await _throttle(user, settings)
    return _job_out(await _enqueue(user, 'ogr_to_interlis', body.model_dump()))


@router.get('/mddtwr/imports/{job_id}')
async def get_import(
    job_id: str,
    user: asyncpg.Record = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """What the reading end did: layers matched, fields used and dropped, the verdict."""
    row = await _job(job_id, 'ogr_to_interlis', user)
    path = _dir(settings, row) / mddtwr_jobs.IMPORT_REPORT
    report = json.loads(path.read_text(encoding='utf-8')) if path.is_file() else None
    return {'id': str(row['id']), 'status': row['status'], 'error': row['error'], 'report': report}


@router.get('/mddtwr/imports/{job_id}/files/{name}')
async def download_import_file(
    job_id: str, name: str,
    user: asyncpg.Record = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> FileResponse:
    row = await _job(job_id, 'ogr_to_interlis', user)
    if name not in mddtwr_jobs.IMPORT_DOWNLOADS:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Not found')
    path = _dir(settings, row) / name
    if not path.is_file():
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Not found')
    return FileResponse(path, filename=name, media_type=mddtwr_jobs.IMPORT_DOWNLOADS[name])


@router.post('/jobs/mddtwr/export', response_model=JobOut, status_code=status.HTTP_202_ACCEPTED)
async def create_export(
    body: InterlisToOgrRequest,
    user: asyncpg.Record = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> JobOut:
    """Element D, writing: a transformation result in an OGR format."""
    if body.output_format not in tools.OGR_OUTPUT_FORMATS or body.output_format == 'PostgreSQL':
        raise HTTPException(status.HTTP_400_BAD_REQUEST, 'Unsupported output format')
    await _job(body.result_job_id, 'umlt_transform', user, owner_only=True)
    await _throttle(user, settings)
    return _job_out(await _enqueue(user, 'interlis_to_ogr', body.model_dump()))


@router.get('/mddtwr/exports/{job_id}/files/{name}')
async def download_export_file(
    job_id: str, name: str,
    user: asyncpg.Record = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> FileResponse:
    row = await _job(job_id, 'interlis_to_ogr', user)
    if name not in mddtwr_jobs.EXPORT_DOWNLOADS:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Not found')
    path = _dir(settings, row) / name
    if not path.is_file():
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Not found')
    return FileResponse(path, filename=name, media_type=mddtwr_jobs.EXPORT_DOWNLOADS[name])
