"""Job worker — runs ogr2ogr and ili2pg outside the request path.

Runs as its own container from the same image family as the API, but built on a
GDAL + JRE base (backend/Dockerfile.worker). Jobs are claimed with
FOR UPDATE SKIP LOCKED, so several workers can run without coordination.
"""

import asyncio
import json
import logging
import os
import re
import shutil
import signal
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import asyncpg

from app.config import Settings, get_settings
from app.db import app_pool, close_pools, init_pools
from app.services import (
    course_material,
    diagram,
    federal_data,
    mddtwr_jobs,
    tools,
    umlt_jobs,
    validation,
)
from app.services.job_commands import build_command as _build_command

logging.basicConfig(
    level=logging.INFO, format='%(asctime)s %(levelname)-8s %(name)s: %(message)s'
)
log = logging.getLogger('interop.worker')

_shutdown = asyncio.Event()

# Truncation guard: a chatty ili2pg run can emit megabytes, and the log column is
# read back into the browser on every poll.
MAX_LOG_CHARS = 200_000

# A single malformed transfer file can produce tens of thousands of findings.
# The counts stay exact; only the stored list is capped, because nobody reads
# past the first few hundred and the report has to stay loadable.
MAX_STORED_FINDINGS = 2_000


# Environment variables the tools must never see. The worker process holds the
# application secrets (JWT signing key, the Fernet key that decrypts seat
# passwords, the database passwords), and none of ogr2ogr, ili2pg or ilivalidator
# needs any of them — database credentials are passed to those tools on the
# command line, per job, as the participant's own role. Handing the subprocess
# the full environment turned a file-read in a converter (see the GDAL input
# allowlist in services/tools.py) into a read of /proc/self/environ and therefore
# of every secret. The tool now starts from a scrubbed copy instead.
_SECRET_ENV_PREFIXES = (
    'JWT_', 'APP_ENCRYPTION_KEY', 'APP_DB_', 'COURSE_DB_DSN', 'POSTGRES_',
    'IP_HASH_SALT', 'BOOTSTRAP_ADMIN_',
)


def _tool_env() -> dict[str, str]:
    """The environment a conversion subprocess inherits: everything the image
    needs (PATH, GDAL/PROJ data dirs, Java) minus every application secret."""
    return {
        k: v for k, v in os.environ.items()
        if not any(k == p or k.startswith(p) for p in _SECRET_ENV_PREFIXES)
    }


def _outputs_dir(settings: Settings, job_id: str) -> Path:
    path = Path(settings.data_dir) / 'outputs' / job_id
    path.mkdir(parents=True, exist_ok=True)
    return path


async def _seat_for_job(conn: asyncpg.Connection, job: asyncpg.Record) -> asyncpg.Record | None:
    """The seat whose PostgreSQL credentials this job runs as.

    Tools authenticate as the participant, never as the API role, so PostgreSQL
    permissions — not application logic — decide what a job can touch.
    """
    if job['seat_id']:
        return await conn.fetchrow(
            'SELECT s.*, c.seat_pad, c.schema_suffixes, c.code '
            'FROM seat s JOIN course c ON c.id = s.course_id WHERE s.id = $1',
            job['seat_id'],
        )
    return await conn.fetchrow(
        'SELECT s.*, c.seat_pad, c.schema_suffixes, c.code '
        'FROM seat s JOIN course c ON c.id = s.course_id '
        'WHERE s.claimed_by = $1 ORDER BY c.starts_on DESC LIMIT 1',
        job['user_id'],
    )


async def _resolve_source(conn: asyncpg.Connection, settings: Settings,
                          params: dict) -> Path | None:
    """Locate the input file: either an upload or a shipped course dataset."""
    if params.get('upload_id'):
        row = await conn.fetchrow(
            'SELECT stored_path FROM upload WHERE id = $1', params['upload_id']
        )
        if row is None:
            raise FileNotFoundError('Upload not found')
        return Path(row['stored_path'])

    if params.get('job_id'):
        # The transfer file an ogr_to_interlis job wrote (full MDDTWR). Like an
        # upload it is resolved by id alone; the route checked that it belongs to
        # the user who enqueued this job.
        row = await conn.fetchrow(
            "SELECT output_path FROM job WHERE id = $1 AND kind = 'ogr_to_interlis' "
            "AND status = 'succeeded'", params['job_id'],
        )
        outputs = (Path(settings.data_dir) / 'outputs').resolve()
        path = Path(row['output_path']).resolve() if row and row['output_path'] else None
        if path is None or not path.is_relative_to(outputs) or not path.is_file():
            raise FileNotFoundError('The converted transfer file is not available (any more)')
        return path

    if params.get('material_key'):
        candidate = course_material.resolve(settings, params['material_key'])
        if candidate is None:
            raise FileNotFoundError(f'Unknown course material: {params["material_key"]!r}')
        return candidate

    return None


async def _exec_streamed(
    conn: asyncpg.Connection, settings: Settings, job: asyncpg.Record,
    cmd: list[str], out_dir: Path, timeout: int, *, reset_log: bool,
) -> tuple[int, list[str]]:
    """Run one tool subprocess, streaming its output into job.log, and return its
    exit code and the captured lines. `reset_log=False` appends to an existing log
    so a multi-step job (ili2c → ili2py) shows both commands. Raises on timeout,
    having killed the process."""
    header = f'$ {tools.redact(cmd)}\n\n'
    if reset_log:
        await conn.execute('UPDATE job SET log = $2 WHERE id = $1', job['id'], header)
    else:
        await conn.execute(
            'UPDATE job SET log = left(log || $2, $3) WHERE id = $1',
            job['id'], header, MAX_LOG_CHARS,
        )

    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
        cwd=str(out_dir),
        env=_tool_env(),
    )
    chunks: list[str] = [header]

    async def _pump() -> None:
        assert proc.stdout is not None
        async for raw in proc.stdout:
            line = raw.decode('utf-8', errors='replace')
            chunks.append(line)
            await conn.execute(
                'UPDATE job SET log = left(log || $2, $3) WHERE id = $1',
                job['id'], line, MAX_LOG_CHARS,
            )

    try:
        await asyncio.wait_for(_pump(), timeout=timeout)
        rc = await asyncio.wait_for(proc.wait(), timeout=30)
    except asyncio.TimeoutError:
        proc.kill()
        raise
    return rc, chunks


async def _run_diagram(
    conn: asyncpg.Connection, settings: Settings, job: asyncpg.Record,
    out_dir: Path, params: dict,
) -> None:
    """Render an INTERLIS model as a mermaid class diagram: compile it to IMD16
    with ili2c, then run ili2py over the metamodel. The stored output is the
    mermaid file, which the browser fetches and draws."""
    job_id = str(job['id'])
    try:
        source = await _resolve_source(conn, settings, params)
        if source is None or source.suffix.lower() != '.ili':
            raise ValueError('A model diagram needs an INTERLIS model file (.ili)')
    except Exception as exc:
        await _finish(conn, job_id, 'failed', log_text=f'[error] {exc}\n', error=str(exc))
        return

    imd_path = out_dir / 'model.imd'
    cmd_compile = tools.ili2c_imd16_command(settings, model_path=source, out_imd=imd_path)
    # Without a filter, ili2py draws INTERLIS's own classes too: default to the
    # models the file itself declares.
    declared = diagram.read_declared_models(source)
    models = params.get('models') or ','.join(declared) or None
    cmd_diagram = tools.ili2py_diagram_command(
        settings, imd_path=imd_path, out_dir=out_dir, models=models
    )
    timeout = settings.job_timeout_seconds
    try:
        rc, _ = await _exec_streamed(conn, settings, job, cmd_compile, out_dir, timeout,
                                     reset_log=True)
        if rc != 0 or not imd_path.exists():
            await _finish(conn, job_id, 'failed',
                          error='Das Modell liess sich nicht kompilieren (ili2c).')
            return
        rc, _ = await _exec_streamed(conn, settings, job, cmd_diagram, out_dir, timeout,
                                     reset_log=False)
    except asyncio.TimeoutError:
        await _finish(conn, job_id, 'failed', error=f'Timed out after {timeout}s')
        return

    result = out_dir / 'mermaid' / 'diagram.md'
    if rc != 0 or not result.is_file():
        await _finish(conn, job_id, 'failed',
                      error='Das Diagramm konnte nicht erzeugt werden (ili2py).')
        return
    # Inline geometry types are called TYPE by ili2py; name them. A failure here
    # costs only the correction, never the diagram.
    note = ''
    try:
        wanted = (models or '').split(',') if models else declared
        text, count = diagram.name_anonymous_types(
            result.read_text(encoding='utf-8'), diagram.anonymous_type_labels(imd_path, wanted))
        if count:
            result.write_text(text, encoding='utf-8')
            note = f'\n[diagram] {count} attribute type(s) named instead of TYPE\n'
    except Exception as exc:  # noqa: BLE001 - the diagram stands without the correction
        note = f'\n[diagram] types left as ili2py wrote them: {exc}\n'
    await _finish(conn, job_id, 'succeeded', output_path=str(result), log_text=note or None)


async def _run_job(conn: asyncpg.Connection, settings: Settings, job: asyncpg.Record) -> None:
    job_id = str(job['id'])
    out_dir = _outputs_dir(settings, job_id)
    params = job['params'] if isinstance(job['params'], dict) else json.loads(job['params'])

    # A model diagram is two tools chained (ili2c then ili2py), so it has its own
    # path rather than a single command.
    if job['kind'] == 'ili2py_diagram':
        await _run_diagram(conn, settings, job, out_dir, params)
        return

    # The semantic transformation is a chain of tools as well — compiler,
    # one-to-one processor, engine, validator — and lives in a module of its own.
    if job['kind'] == 'umlt_setup':
        await umlt_jobs.run_setup(conn, settings, job, out_dir, params,
                                  exec_streamed=_exec_streamed, finish=_finish,
                                  resolve_source=_resolve_source)
        return
    if job['kind'] == 'umlt_transform':
        await umlt_jobs.run_transform(conn, settings, job, out_dir, params,
                                      exec_streamed=_exec_streamed, finish=_finish)
        return
    if job['kind'] == 'federal_data':
        await federal_data.run_job(conn, settings, job, out_dir, params,
                                   exec_streamed=_exec_streamed, finish=_finish,
                                   resolve_source=_resolve_source)
        return
    # The two ends of the full MDDTWR: other formats in and out.
    if job['kind'] == 'ogr_to_interlis':
        await mddtwr_jobs.run_import(conn, settings, job, out_dir, params,
                                     exec_streamed=_exec_streamed, finish=_finish,
                                     resolve_source=_resolve_source)
        return
    if job['kind'] == 'interlis_to_ogr':
        await mddtwr_jobs.run_export(conn, settings, job, out_dir, params,
                                     exec_streamed=_exec_streamed, finish=_finish)
        return

    try:
        seat = await _seat_for_job(conn, job)
        source = await _resolve_source(conn, settings, params)
        cmd, out_path = _build_command(settings, job, seat, source, out_dir)
    except Exception as exc:  # configuration/validation failure — no process started
        await _finish(conn, job_id, 'failed', log_text=f'[error] {exc}\n', error=str(exc))
        return

    timeout = _timeout_for(settings, job['kind'])
    try:
        rc, chunks = await _exec_streamed(conn, settings, job, cmd, out_dir, timeout, reset_log=True)
    except asyncio.TimeoutError:
        await _finish(conn, job_id, 'failed', error=f'Timed out after {timeout}s')
        return

    if job['kind'] == 'ilivalidator':
        # A non-zero exit means the *data* is invalid, not that the job failed.
        # Keeping those two apart is the whole point of the module: an invalid
        # file is a result to work with, not an error to report.
        complete_log = chunks[0] + validation.complete_log_text(out_path, chunks[1:])
        await _store_validation(conn, job, complete_log, rc, out_path)
        return

    if rc != 0:
        await _finish(conn, job_id, 'failed', error=f'{cmd[0]} exited with code {rc}')
        return

    stored_output = None
    if out_path is not None:
        if out_path.is_file():
            stored_output = str(out_path)
        elif out_path.is_dir():
            # Shapefile writes a *directory* of .shp/.dbf/.shx/.prj — hand back one
            # archive. is_file()/is_dir() rather than exists(): a directory exists
            # too, and treating it as the download made FileResponse raise, so the
            # participant received the error body as their "result" while the job
            # still showed SUCCEEDED.
            #
            # The archive is named after the directory and therefore lands beside
            # it, not inside it, and cannot become a member of itself.
            stored_output = shutil.make_archive(str(out_path), 'zip', root_dir=out_path)
        elif any(out_dir.iterdir()):
            # A driver wrote something under a name we did not predict. Hand back
            # everything rather than silently losing it. Built in a temporary
            # directory, then moved in: an archive created inside the directory it
            # is archiving can end up containing itself.
            log.warning('job %s: no output at %s, archiving the whole job directory',
                        job_id, out_path)
            with tempfile.TemporaryDirectory() as tmp:
                built = shutil.make_archive(str(Path(tmp) / 'result'), 'zip', root_dir=out_dir)
                stored_output = str(shutil.move(built, out_dir / 'result.zip'))
    await _finish(conn, job_id, 'succeeded', output_path=stored_output)


def _timeout_for(settings: Settings, kind: str) -> int:
    """Validation is repeated while fixing a file, so it gets a tighter budget
    than a full schema import."""
    if kind == 'ilivalidator':
        return settings.validation_timeout_seconds
    return settings.job_timeout_seconds


async def _store_validation(conn: asyncpg.Connection, job: asyncpg.Record, log_text: str,
                            rc: int, log_path: Path | None) -> None:
    """Persist the parsed report and attach the instructor hints.

    `log_text` is the complete tool output — see `validation.complete_log_text`.
    It also
    replaces what was streamed into `job.log` while the tool ran, so the raw-log
    toggle in the report shows the same findings the report was built from rather
    than the truncated stdout.
    """
    job_id = job['id']
    parsed = validation.parse_log(log_text)
    await conn.execute(
        'UPDATE job SET log = left($2, $3) WHERE id = $1', job_id, log_text, MAX_LOG_CHARS
    )

    # No verdict line at all *and* a bad exit code: the tool never got as far as
    # validating (missing jar, unreadable file, killed JVM). That is a failure.
    if parsed.ok is None and rc != 0:
        await _finish(conn, str(job_id), 'failed',
                      error=f'ilivalidator exited with code {rc} without a verdict')
        return

    ok = bool(parsed.ok) and parsed.error_count == 0

    hints = await conn.fetch(
        'SELECT id, match_pattern FROM validation_hint WHERE is_active ORDER BY sort, id'
    )
    # Compiled once per job, then matched in-process: one query beats one round
    # trip per finding, and a broken pattern must not take a job down with it.
    compiled: list[tuple[int, re.Pattern[str]]] = []
    for hint in hints:
        try:
            compiled.append((hint['id'], re.compile(hint['match_pattern'], re.IGNORECASE)))
        except re.error:
            log.warning('validation_hint %s has an invalid pattern, skipped', hint['id'])

    def _hint_for(message: str) -> int | None:
        for hint_id, pattern in compiled:
            if pattern.search(message):
                return hint_id
        return None

    rows = [
        (job_id, seq, f.severity, f.message, f.object_tid, f.class_name,
         f.source_file, f.line_no, f.group_key, _hint_for(f.message))
        for seq, f in enumerate(parsed.findings[:MAX_STORED_FINDINGS])
    ]

    async with conn.transaction():
        await conn.execute('DELETE FROM validation_finding WHERE job_id = $1', job_id)
        if rows:
            await conn.executemany(
                'INSERT INTO validation_finding (job_id, seq, severity, message, object_tid, '
                'class_name, source_file, line_no, group_key, hint_id) '
                'VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10)',
                rows,
            )
        await conn.execute(
            'INSERT INTO validation_result (job_id, ok, error_count, warning_count, '
            'info_count, tool_version, model_names) VALUES ($1,$2,$3,$4,$5,$6,$7) '
            'ON CONFLICT (job_id) DO UPDATE SET ok = EXCLUDED.ok, '
            'error_count = EXCLUDED.error_count, warning_count = EXCLUDED.warning_count, '
            'info_count = EXCLUDED.info_count, tool_version = EXCLUDED.tool_version, '
            'model_names = EXCLUDED.model_names',
            job_id, ok, parsed.error_count, parsed.warning_count, parsed.info_count,
            parsed.tool_version, parsed.model_names,
        )

    await _finish(conn, str(job_id), 'succeeded',
                  output_path=str(log_path) if log_path and log_path.exists() else None)
    log.info('validation %s: ok=%s errors=%d warnings=%d',
             job_id, ok, parsed.error_count, parsed.warning_count)


async def _finish(conn: asyncpg.Connection, job_id: str, status: str, *,
                  log_text: str | None = None, error: str | None = None,
                  output_path: str | None = None) -> None:
    await conn.execute(
        'UPDATE job SET status = $2, error = $3, output_path = $4, finished_at = now(), '
        'log = CASE WHEN $5::text IS NULL THEN log ELSE left(log || $5, $6) END '
        'WHERE id = $1',
        job_id, status, error, output_path, log_text, MAX_LOG_CHARS,
    )
    log.info('job %s -> %s%s', job_id, status, f' ({error})' if error else '')


async def _claim_one(conn: asyncpg.Connection) -> asyncpg.Record | None:
    """Take the oldest queued job. SKIP LOCKED keeps parallel workers independent."""
    async with conn.transaction():
        job = await conn.fetchrow(
            "SELECT * FROM job WHERE status = 'queued' ORDER BY created_at "
            'FOR UPDATE SKIP LOCKED LIMIT 1'
        )
        if job is None:
            return None
        return await conn.fetchrow(
            "UPDATE job SET status = 'running', started_at = now(), attempts = attempts + 1 "
            'WHERE id = $1 RETURNING *',
            job['id'],
        )


# A job may be retried this often before it is given up on. Three is enough to
# survive a deploy that restarts the worker mid-conversion, and few enough that a
# job which reliably kills the worker cannot loop forever.
MAX_ATTEMPTS = 3


async def _requeue_stale(settings: Settings) -> None:
    """Recover jobs abandoned mid-flight.

    `_claim_one` only ever picks up `queued` rows, so a job whose worker was
    restarted — a deploy, an OOM kill, a crash — stays `running` for good and the
    participant watches a spinner that will never resolve. Nothing else in the
    system cleans this up.

    A job that is genuinely still running cannot outlive its own timeout by much,
    since the worker kills it; anything older than that plus a margin is orphaned.
    """
    pool = app_pool()
    cutoff = settings.job_timeout_seconds + 300
    rows = await pool.fetch(
        """
        UPDATE job
           SET status  = CASE WHEN attempts >= $2 THEN 'failed' ELSE 'queued' END,
               error   = CASE WHEN attempts >= $2
                              THEN 'Abgebrochen: der Auftrag hat den Worker mehrfach '
                                   'nicht überlebt.'
                              ELSE NULL END,
               finished_at = CASE WHEN attempts >= $2 THEN now() ELSE NULL END
         WHERE status = 'running'
           AND started_at < now() - make_interval(secs => $1::int)
        RETURNING id, kind, attempts, status
        """,
        cutoff, MAX_ATTEMPTS,
    )
    for row in rows:
        log.warning('stale job %s (%s, attempt %d) -> %s',
                    row['id'], row['kind'], row['attempts'], row['status'])
    if rows:
        log.warning('recovered %d job(s) left running by a previous worker', len(rows))


# The privacy policy promises the consent log is kept "at most 2 years". Nothing
# enforced that before; the sweep below does.
CONSENT_RETENTION_DAYS = 730


async def _cleanup_expired(settings: Settings) -> None:
    """Enforce the retention windows the privacy policy states (DSGVO storage
    limitation). Runs hourly from the worker loop.

    Three things expire, none of which used to be removed in full:
      - finished jobs and their logs, after FILE_RETENTION_DAYS. Deleting the row
        cascades to validation_result / validation_finding, and its output
        directory is removed too — including the directories of failed or
        timed-out jobs, whose output_path is NULL and which therefore leaked disk
        forever under the old "only NULL out the path" approach.
      - uploads, after the same window.
      - consent records, after two years.
    """
    days = str(settings.file_retention_days)
    pool = app_pool()

    expired_jobs = await pool.fetch(
        "SELECT id FROM job WHERE finished_at < now() - ($1 || ' days')::interval",
        days,
    )
    outputs_root = Path(settings.data_dir) / 'outputs'
    for row in expired_jobs:
        job_dir = outputs_root / str(row['id'])
        if job_dir.is_dir():
            shutil.rmtree(job_dir, ignore_errors=True)
    if expired_jobs:
        await pool.execute(
            'DELETE FROM job WHERE id = ANY($1::uuid[])',
            [row['id'] for row in expired_jobs],
        )

    uploads = await pool.fetch(
        "SELECT id, stored_path FROM upload WHERE created_at < now() - ($1 || ' days')::interval",
        days,
    )
    for row in uploads:
        Path(row['stored_path']).unlink(missing_ok=True)
    if uploads:
        await pool.execute(
            'DELETE FROM upload WHERE id = ANY($1::uuid[])', [row['id'] for row in uploads]
        )

    consents = await pool.execute(
        "DELETE FROM consent WHERE created_at < now() - ($1 || ' days')::interval",
        str(CONSENT_RETENTION_DAYS),
    )

    if expired_jobs or uploads or consents != 'DELETE 0':
        log.info('retention: removed %d jobs, %d uploads, consent(%s)',
                 len(expired_jobs), len(uploads), consents)


async def main() -> None:
    settings = get_settings()
    settings.validate_security()
    await init_pools(settings)
    log.info('worker started (poll=%.1fs, timeout=%ds)',
             settings.worker_poll_seconds, settings.job_timeout_seconds)

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            loop.add_signal_handler(sig, _shutdown.set)
        except NotImplementedError:  # Windows dev shell
            pass

    # Before taking new work, hand back anything the previous worker was holding
    # when it stopped — otherwise a deploy silently strands whatever was running.
    try:
        await _requeue_stale(settings)
    except Exception:
        log.exception('stale-job recovery failed')

    last_cleanup = datetime.now(timezone.utc)
    db_failures = 0
    try:
        while not _shutdown.is_set():
            try:
                async with app_pool().acquire() as conn:
                    job = await _claim_one(conn)
                    if job is not None:
                        try:
                            await _run_job(conn, settings, job)
                        except Exception:
                            log.exception('job %s crashed', job['id'])
                            await _finish(conn, str(job['id']), 'failed',
                                          error='Internal worker error')
                        db_failures = 0
                        continue
                db_failures = 0
            except Exception as exc:
                # The database going away is a normal event, not a fatal one: the
                # db container gets recreated on every deploy, and while it is
                # gone its hostname does not even resolve. Acquiring a connection
                # used to sit outside any handler, so that ordinary blip killed
                # the worker outright — and took the in-flight job's status with
                # it. Back off and keep polling instead; the container's restart
                # policy is a last resort, not the recovery mechanism.
                db_failures += 1
                delay = min(60.0, settings.worker_poll_seconds * 2 ** min(db_failures, 5))
                logger = log.error if db_failures > 5 else log.warning
                logger('database unavailable (%d in a row): %s — retrying in %.0fs',
                       db_failures, exc, delay)
                try:
                    await asyncio.wait_for(_shutdown.wait(), timeout=delay)
                except asyncio.TimeoutError:
                    pass
                continue

            now = datetime.now(timezone.utc)
            if (now - last_cleanup).total_seconds() > 3600:
                last_cleanup = now
                try:
                    await _cleanup_expired(settings)
                except Exception:
                    log.exception('retention cleanup failed')
                try:
                    # Also catches a job orphaned by a crash of *this* worker's
                    # process pool rather than of the container.
                    await _requeue_stale(settings)
                except Exception:
                    log.exception('stale-job recovery failed')

            try:
                await asyncio.wait_for(_shutdown.wait(), timeout=settings.worker_poll_seconds)
            except asyncio.TimeoutError:
                pass
    finally:
        await close_pools()
        log.info('worker stopped')


if __name__ == '__main__':
    os.environ.setdefault('PYTHONUNBUFFERED', '1')
    asyncio.run(main())
