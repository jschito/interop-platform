"""XTF/ITF validation against the INTERLIS model.

The self-service half of the MDDTWR loop: upload a transfer file, get back a
report grouped by kind of problem, fix, repeat. Everything slow happens in the
worker (see app/worker.py); this module only enqueues and reads back.
"""

import json
import re
from pathlib import Path

import asyncpg
from fastapi import APIRouter, Depends, HTTPException, status

from app.config import Settings, get_settings
from app.db import app_pool
from app.schemas import (
    JobOut,
    ValidationHintIn,
    ValidationHintOut,
    ValidationOverviewRow,
    ValidationReport,
    ValidationRequest,
    ValidationSummary,
)
from app.security import audit, current_user, require_staff
from app.services.validation import detect_model

router = APIRouter(prefix='/api/v1', tags=['validation'])

# ilivalidator reads INTERLIS transfer formats only. Anything else would fail
# inside the worker with a message nobody can act on, so it is rejected here.
ALLOWED_SUFFIXES = {'.xtf', '.itf', '.xml'}


def _summary(row: asyncpg.Record) -> ValidationSummary:
    return ValidationSummary(
        job_id=str(row['job_id']),
        status=row['status'],
        file_name=row['file_name'] or '',
        ok=row['ok'],
        error_count=row['error_count'] or 0,
        warning_count=row['warning_count'] or 0,
        info_count=row['info_count'] or 0,
        tool_version=row['tool_version'] or '',
        model_names=list(row['model_names'] or []),
        created_at=row['created_at'],
        finished_at=row['finished_at'],
    )


# The list and detail views both need the job joined to its result; a job that
# is still queued has no result row yet, hence the LEFT JOIN.
_SUMMARY_SELECT = """
    SELECT j.id AS job_id, j.status, j.created_at, j.finished_at,
           COALESCE(u.original_name, j.params->>'material_key') AS file_name,
           r.ok, r.error_count, r.warning_count, r.info_count,
           r.tool_version, r.model_names
      FROM job j
      LEFT JOIN validation_result r ON r.job_id = j.id
      LEFT JOIN upload u ON u.id = NULLIF(j.params->>'upload_id', '')::uuid
     WHERE j.kind = 'ilivalidator'
"""


# ------------------------------------------------------------- enqueue


@router.post('/jobs/ilivalidator', response_model=JobOut,
             status_code=status.HTTP_202_ACCEPTED)
async def create_validation_job(
    body: ValidationRequest,
    user: asyncpg.Record = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> JobOut:
    if not body.upload_id and not body.material_key:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            'Wählen Sie eine hochgeladene Datei oder einen Kursdatensatz.',
        )

    pool = app_pool()
    source_path: Path | None = None

    if body.upload_id:
        row = await pool.fetchrow(
            'SELECT original_name, stored_path FROM upload WHERE id = $1 AND user_id = $2',
            body.upload_id, user['id'],
        )
        if row is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, 'Upload nicht gefunden')
        if Path(row['original_name']).suffix.lower() not in ALLOWED_SUFFIXES:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                'Nur INTERLIS-Transferdateien (.xtf, .itf, .xml) können validiert werden.',
            )
        source_path = Path(row['stored_path'])
    else:
        base = Path(settings.course_material_dir).resolve()
        candidate = (base / body.material_key).resolve()
        # Same containment check as the worker: a crafted key must not escape
        # the read-only material mount.
        if not candidate.is_relative_to(base) or not candidate.is_file():
            raise HTTPException(status.HTTP_404_NOT_FOUND, 'Kursdatensatz nicht gefunden')
        if candidate.suffix.lower() not in ALLOWED_SUFFIXES:
            raise HTTPException(status.HTTP_400_BAD_REQUEST,
                                'Diese Datei ist keine INTERLIS-Transferdatei.')
        source_path = candidate

    # Throttle per user: validating repeatedly is the exercise, so the limit is
    # high enough never to bite a working student and low enough to stop a loop.
    recent = await pool.fetchval(
        "SELECT count(*) FROM job WHERE user_id = $1 AND kind = 'ilivalidator' "
        "AND created_at > now() - interval '1 hour'",
        user['id'],
    )
    if recent >= settings.validation_max_per_hour:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            f'Mehr als {settings.validation_max_per_hour} Validierungen pro Stunde. '
            'Bitte warten Sie einen Moment.',
        )

    params = body.model_dump()
    # Recorded for the report header. ilivalidator finds the model by itself, so
    # a failure to detect one here is not an error.
    params['detected_model'] = detect_model(source_path) if source_path else None

    seat_id = await pool.fetchval(
        'SELECT s.id FROM seat s JOIN course c ON c.id = s.course_id '
        'WHERE s.claimed_by = $1 ORDER BY c.starts_on DESC LIMIT 1',
        user['id'],
    )
    row = await pool.fetchrow(
        'INSERT INTO job (user_id, seat_id, kind, params) '
        "VALUES ($1, $2, 'ilivalidator', $3) RETURNING *",
        user['id'], seat_id, json.dumps(params),
    )
    return JobOut(
        id=str(row['id']), kind=row['kind'], status=row['status'],
        params=params, log=row['log'], error=row['error'], output_path=None,
        created_at=row['created_at'], started_at=row['started_at'],
        finished_at=row['finished_at'],
    )


# --------------------------------------------------------------- reading


@router.get('/validation', response_model=list[ValidationSummary])
async def list_validations(
    user: asyncpg.Record = Depends(current_user),
) -> list[ValidationSummary]:
    rows = await app_pool().fetch(
        _SUMMARY_SELECT + ' AND j.user_id = $1 ORDER BY j.created_at DESC LIMIT 50',
        user['id'],
    )
    return [_summary(r) for r in rows]


@router.get('/validation/{job_id}', response_model=ValidationReport)
async def get_validation(
    job_id: str,
    user: asyncpg.Record = Depends(current_user),
) -> ValidationReport:
    pool = app_pool()
    # Staff may read any report (that is the instructor overview); everyone else
    # only their own.
    is_staff = user['role'] in ('admin', 'instructor')
    row = await pool.fetchrow(
        _SUMMARY_SELECT + (' AND j.id = $1' if is_staff else ' AND j.id = $1 AND j.user_id = $2'),
        *([job_id] if is_staff else [job_id, user['id']]),
    )
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Validierung nicht gefunden')

    findings = await pool.fetch(
        'SELECT f.seq, f.severity, f.message, f.object_tid, f.class_name, f.source_file, '
        '       f.line_no, f.group_key, h.title AS hint_title, h.hint_md '
        '  FROM validation_finding f '
        '  LEFT JOIN validation_hint h ON h.id = f.hint_id '
        ' WHERE f.job_id = $1 ORDER BY f.seq',
        job_id,
    )

    # Grouping happens here rather than in SQL because the client needs both the
    # group and its members, and the lists are small enough to shape in Python.
    groups: dict[tuple[str, str], dict] = {}
    for f in findings:
        key = (f['severity'], f['group_key'])
        group = groups.setdefault(key, {
            'severity': f['severity'],
            'group_key': f['group_key'],
            'sample_message': f['message'],
            'hint_title': f['hint_title'],
            'hint_md': f['hint_md'],
            'count': 0,
            'findings': [],
        })
        group['count'] += 1
        # Only the first few of each kind travel to the browser; the rest are
        # the same problem again and are covered by the count.
        if len(group['findings']) < 25:
            group['findings'].append({
                'seq': f['seq'],
                'message': f['message'],
                'object_tid': f['object_tid'],
                'class_name': f['class_name'],
                'source_file': f['source_file'],
                'line_no': f['line_no'],
            })

    order = {'error': 0, 'warning': 1, 'info': 2}
    grouped = sorted(groups.values(), key=lambda g: (order[g['severity']], -g['count']))

    return ValidationReport(summary=_summary(row), groups=grouped)


@router.get('/validation/{job_id}/log')
async def get_validation_log(
    job_id: str,
    user: asyncpg.Record = Depends(current_user),
) -> dict[str, str]:
    """The unedited tool output — the report is a reading aid, not a replacement."""
    is_staff = user['role'] in ('admin', 'instructor')
    row = await app_pool().fetchrow(
        "SELECT log FROM job WHERE id = $1 AND kind = 'ilivalidator'"
        + ('' if is_staff else ' AND user_id = $2'),
        *([job_id] if is_staff else [job_id, user['id']]),
    )
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Validierung nicht gefunden')
    return {'log': row['log']}


# ------------------------------------------------------------- instructor


@router.get('/admin/validation/overview', response_model=list[ValidationOverviewRow])
async def validation_overview(
    course_code: str | None = None,
    _: asyncpg.Record = Depends(require_staff),
) -> list[ValidationOverviewRow]:
    """Latest validation per participant — who has a clean file and who does not."""
    rows = await app_pool().fetch(
        """
        SELECT DISTINCT ON (j.user_id)
               j.id AS job_id, j.user_id, j.status, j.created_at,
               au.email, au.display_name, s.db_role, c.code AS course_code,
               r.ok, r.error_count, r.warning_count,
               COALESCE(u.original_name, j.params->>'material_key') AS file_name
          FROM job j
          JOIN app_user au ON au.id = j.user_id
          LEFT JOIN validation_result r ON r.job_id = j.id
          LEFT JOIN upload u ON u.id = NULLIF(j.params->>'upload_id', '')::uuid
          LEFT JOIN seat s ON s.id = j.seat_id
          LEFT JOIN course c ON c.id = s.course_id
         WHERE j.kind = 'ilivalidator'
           AND ($1::text IS NULL OR c.code = $1)
         -- j.id only breaks a created_at tie, so the row cannot flap between
         -- refreshes when two jobs land in the same instant.
         ORDER BY j.user_id, j.created_at DESC, j.id DESC
        """,
        course_code,
    )
    return [
        ValidationOverviewRow(
            job_id=str(r['job_id']),
            email=r['email'],
            display_name=r['display_name'] or '',
            db_role=r['db_role'],
            course_code=r['course_code'],
            status=r['status'],
            ok=r['ok'],
            error_count=r['error_count'] or 0,
            warning_count=r['warning_count'] or 0,
            file_name=r['file_name'] or '',
            created_at=r['created_at'],
        )
        for r in rows
    ]


# ------------------------------------------------------------------ hints


@router.get('/validation-hints', response_model=list[ValidationHintOut])
async def list_hints(_: asyncpg.Record = Depends(require_staff)) -> list[ValidationHintOut]:
    rows = await app_pool().fetch(
        'SELECT * FROM validation_hint ORDER BY sort, id'
    )
    return [
        ValidationHintOut(
            id=r['id'], match_pattern=r['match_pattern'], title=r['title'],
            hint_md=r['hint_md'], sort=r['sort'], is_active=r['is_active'],
        )
        for r in rows
    ]


@router.post('/validation-hints', response_model=ValidationHintOut,
             status_code=status.HTTP_201_CREATED)
async def create_hint(
    body: ValidationHintIn,
    user: asyncpg.Record = Depends(require_staff),
) -> ValidationHintOut:
    try:
        re.compile(body.match_pattern)
    except re.error as exc:
        # Caught here rather than in the worker: a broken pattern would
        # otherwise be silently skipped on every job from now on.
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY,
                            f'Ungültiger regulärer Ausdruck: {exc}')

    pool = app_pool()
    row = await pool.fetchrow(
        'INSERT INTO validation_hint (match_pattern, title, hint_md, sort, created_by) '
        'VALUES ($1,$2,$3,$4,$5) '
        'ON CONFLICT (match_pattern) DO UPDATE SET title = EXCLUDED.title, '
        'hint_md = EXCLUDED.hint_md, sort = EXCLUDED.sort, is_active = true '
        'RETURNING *',
        body.match_pattern, body.title, body.hint_md, body.sort, user['id'],
    )
    async with pool.acquire() as conn:
        await audit(conn, str(user['id']), 'validation_hint.upsert', body.match_pattern)
    return ValidationHintOut(
        id=row['id'], match_pattern=row['match_pattern'], title=row['title'],
        hint_md=row['hint_md'], sort=row['sort'], is_active=row['is_active'],
    )


@router.delete('/validation-hints/{hint_id}', status_code=status.HTTP_204_NO_CONTENT)
async def delete_hint(
    hint_id: int,
    user: asyncpg.Record = Depends(require_staff),
) -> None:
    pool = app_pool()
    # Deactivated, not deleted: findings from earlier jobs reference the hint,
    # and a past report should keep saying what the student was told at the time.
    updated = await pool.fetchval(
        'UPDATE validation_hint SET is_active = false WHERE id = $1 RETURNING id', hint_id
    )
    if updated is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Hinweis nicht gefunden')
    async with pool.acquire() as conn:
        await audit(conn, str(user['id']), 'validation_hint.deactivate', str(hint_id))
