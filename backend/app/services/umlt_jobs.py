"""The two jobs of the semantic transformation, as the worker runs them.

    umlt_setup      compiles the two models and loads the source data — it sets up
                    what the mdWFS literature calls the service's tightly coupled
                    data source, plus the target model it may be transformed into
    umlt_transform  DoTransform: executes one UMLT mapping against a set-up and
                    leaves a validated target dataset behind

Everything a job produces lies in its own output directory, and a transformation
reads the directory of its set-up. The file names below are the contract between
this module, which writes them, and routers/transform.py, which serves them.

The chain is the MDDTWR, element by element, and each step is a tool run that
shows up in the job log with its command line:

    ili2c            compiler                     model  -> compiled model, XMI
    ili2gpkg         one-to-one processor (in)    XTF/ITF -> source store
    ilivalidator     check                        source data against source model
    umlt             semantic transformation      source store -> target store
    ili2gpkg         one-to-one processor (out)   target store -> XTF/ITF, INTERLIS-GML
    ilivalidator     check                        target data against target model
"""

from __future__ import annotations

import asyncio
import json
import logging
import shutil
from pathlib import Path
from typing import Any, Awaitable, Callable

import asyncpg

from app.config import Settings
from app.services import tools, validation
from app.services.umlt import model as umlt_model
from app.services.umlt import store as umlt_store
from app.services.umlt import syntax, xmi

log = logging.getLogger('interop.worker.umlt')

MODEL_SUFFIXES = {'.ili'}
DATA_SUFFIXES = {'.xtf', '.itf', '.xml'}

SETUP_FILE = 'setup.json'
MODELS_FILE = 'models.json'
REPORT_FILE = 'report.json'
SOURCE_STORE = 'source.gpkg'
TARGET_STORE = 'target.gpkg'
MAPPING_TEXT = 'mapping.ilit'
MAPPING_XMI = 'mapping.xmi'

# What may be downloaded from a job directory, by the name it is served under.
SETUP_DOWNLOADS = {
    'source.xmi': 'application/xml', 'target.xmi': 'application/xml',
    'source-validation.log': 'text/plain', SOURCE_STORE: 'application/geopackage+sqlite3',
}
# The two models as the set-up compiled them (copies of the course file or the
# upload), for the model viewer of the transformation and Full MDDTWR pages.
SETUP_MODEL_FILES = {'source.ili': 'models/source/model.ili', 'target.ili': 'models/target/model.ili'}
RESULT_DOWNLOADS = {
    'target.xtf': 'application/xml', 'target.itf': 'text/plain', 'target.gml': 'application/gml+xml',
    TARGET_STORE: 'application/geopackage+sqlite3', MAPPING_TEXT: 'text/plain',
    MAPPING_XMI: 'application/xml', 'validation.log': 'text/plain', REPORT_FILE: 'application/json',
}

MAX_FINDINGS_IN_REPORT = 60

Exec = Callable[..., Awaitable[tuple[int, list[str]]]]
Finish = Callable[..., Awaitable[None]]
Resolve = Callable[[asyncpg.Connection, Settings, dict], Awaitable[Path | None]]


class _Failed(Exception):
    """A step failed in a way the participant can act on; the message is shown."""


def _validation_summary(log_path: Path, stdout_lines: list[str], rc: int) -> dict[str, Any]:
    """The verdict of one ilivalidator run, small enough to live in a report."""
    text = validation.complete_log_text(log_path, stdout_lines)
    parsed = validation.parse_log(text)
    if parsed.ok is None and rc != 0:
        return {'ran': False, 'ok': None, 'errors': 0, 'warnings': 0, 'findings': [],
                'tool_version': parsed.tool_version}
    groups: dict[tuple[str, str], dict[str, Any]] = {}
    for finding in parsed.findings:
        if finding.severity == 'info':
            continue
        key = (finding.severity, finding.group_key)
        group = groups.setdefault(key, {
            'severity': finding.severity, 'message': finding.message, 'count': 0,
            'class_name': finding.class_name, 'examples': [],
        })
        group['count'] += 1
        if finding.object_tid and len(group['examples']) < 5:
            group['examples'].append(finding.object_tid)
    ordered = sorted(groups.values(), key=lambda g: (g['severity'] != 'error', -g['count']))
    return {
        'ran': True,
        'ok': bool(parsed.ok) and parsed.error_count == 0,
        'errors': parsed.error_count,
        'warnings': parsed.warning_count,
        'findings': ordered[:MAX_FINDINGS_IN_REPORT],
        'tool_version': parsed.tool_version,
    }


async def _step(exec_streamed: Exec, conn: asyncpg.Connection, settings: Settings,
                job: asyncpg.Record, cmd: list[str], out_dir: Path, timeout: int,
                state: dict[str, bool]) -> tuple[int, list[str]]:
    """Run one tool; the first step of a job starts its log, later ones append."""
    rc, chunks = await exec_streamed(conn, settings, job, cmd, out_dir, timeout,
                                     reset_log=not state.get('started'))
    state['started'] = True
    return rc, chunks


def _copy_model(source: Path, directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    # The name is ours, not the uploader's: ili2c finds a model by what a file
    # declares, not by what it is called.
    target = directory / 'model.ili'
    shutil.copyfile(source, target)
    return target


# ------------------------------------------------------------------- set-up


async def run_setup(conn: asyncpg.Connection, settings: Settings, job: asyncpg.Record,
                    out_dir: Path, params: dict, *, exec_streamed: Exec, finish: Finish,
                    resolve_source: Resolve) -> None:
    job_id = str(job['id'])
    state: dict[str, bool] = {}
    timeout = settings.job_timeout_seconds
    try:
        files: dict[str, Path] = {}
        for key, suffixes, what in (('source_model', MODEL_SUFFIXES, 'source model'),
                                    ('target_model', MODEL_SUFFIXES, 'target model'),
                                    ('source_data', DATA_SUFFIXES, 'source data')):
            path = await resolve_source(conn, settings, params.get(key) or {})
            if path is None:
                raise _Failed(f'No {what} selected')
            if path.suffix.lower() not in suffixes:
                raise _Failed(f'The {what} must be one of: {", ".join(sorted(suffixes))}')
            files[key] = path

        descriptions: dict[str, dict[str, Any]] = {}
        model_dirs: dict[str, Path] = {}
        for side in ('source', 'target'):
            model_dirs[side] = out_dir / 'models' / side
            ili = _copy_model(files[f'{side}_model'], model_dirs[side])
            imd = out_dir / f'{side}.imd'
            rc, _ = await _step(exec_streamed, conn, settings, job, tools.ili2c_output_command(
                settings, model_path=ili, out=imd, kind='IMD16', model_dir=model_dirs[side],
            ), out_dir, timeout, state)
            if rc != 0 or not imd.is_file():
                raise _Failed(f'The {side} model does not compile (ili2c) — see the log')
            descriptions[side] = umlt_model.describe_model(imd)
            # The model as XMI is what DescribeFeatureType hands out. A model
            # ili2c cannot draw as UML is still a model that can be transformed.
            await _step(exec_streamed, conn, settings, job, tools.ili2c_output_command(
                settings, model_path=ili, out=out_dir / f'{side}.xmi', kind='UML',
                model_dir=model_dirs[side],
            ), out_dir, timeout, state)

        (out_dir / MODELS_FILE).write_text(
            json.dumps(descriptions, ensure_ascii=False), encoding='utf-8')

        srs_code = int(params.get('srs_code') or 2056)
        source_name = descriptions['source']['name']
        store_path = out_dir / SOURCE_STORE
        rc, _ = await _step(exec_streamed, conn, settings, job, tools.ili2gpkg_schemaimport_command(
            settings, dbfile=store_path, model=source_name, model_dir=model_dirs['source'],
            srs_code=srs_code, baskets=True,
        ), out_dir, timeout, state)
        if rc != 0:
            raise _Failed('ili2gpkg could not derive a table layout from the source model')
        rc, _ = await _step(exec_streamed, conn, settings, job, tools.ili2gpkg_import_command(
            settings, dbfile=store_path, model=source_name, model_dir=model_dirs['source'],
            source=files['source_data'],
        ), out_dir, timeout, state)
        if rc != 0:
            raise _Failed(
                f'The source data could not be read as {source_name} (ili2gpkg --import). '
                'Is the transfer file written against this model?'
            )

        log_path = out_dir / 'source-validation.log'
        rc, chunks = await _step(exec_streamed, conn, settings, job,
                                 tools.ilivalidator_model_dir_command(
                                     settings, source=files['source_data'], log_path=log_path,
                                     model_dir=model_dirs['source']),
                                 out_dir, settings.validation_timeout_seconds, state)
        source_validation = _validation_summary(log_path, chunks[1:], rc)

        store = umlt_store.Store(store_path, descriptions['source'])
        try:
            counts = [{'cls': c['qname'], 'name': c['name'], 'objects': store.count(c['qname'])}
                      for c in descriptions['source']['classes']
                      if c['kind'] == 'class' and store.has_class(c['qname'])]
        finally:
            store.close()

        setup = {
            'source_model': source_name,
            'target_model': descriptions['target']['name'],
            'srs_code': srs_code,
            'source_validation': source_validation,
            'source_counts': counts,
            'files': sorted(n for n in SETUP_DOWNLOADS if (out_dir / n).is_file()),
        }
        (out_dir / SETUP_FILE).write_text(json.dumps(setup, ensure_ascii=False), encoding='utf-8')
    except _Failed as exc:
        await finish(conn, job_id, 'failed', log_text=f'\n[error] {exc}\n', error=str(exc))
        return
    except asyncio.TimeoutError:
        await finish(conn, job_id, 'failed', error=f'Timed out after {timeout}s')
        return
    except (FileNotFoundError, ValueError, umlt_store.StoreError) as exc:
        await finish(conn, job_id, 'failed', log_text=f'\n[error] {exc}\n', error=str(exc))
        return
    await finish(conn, job_id, 'succeeded', output_path=str(out_dir / SETUP_FILE))


# ------------------------------------------------------------ transformation


async def run_transform(conn: asyncpg.Connection, settings: Settings, job: asyncpg.Record,
                        out_dir: Path, params: dict, *, exec_streamed: Exec,
                        finish: Finish) -> None:
    job_id = str(job['id'])
    state: dict[str, bool] = {}
    timeout = settings.job_timeout_seconds
    try:
        setup_row = await conn.fetchrow(
            "SELECT id, status FROM job WHERE id = $1 AND user_id = $2 AND kind = 'umlt_setup'",
            params.get('setup_job_id'), job['user_id'],
        )
        if setup_row is None or setup_row['status'] != 'succeeded':
            raise _Failed('The set-up this transformation belongs to is not available (any more)')
        setup_dir = Path(settings.data_dir) / 'outputs' / str(setup_row['id'])
        try:
            setup = json.loads((setup_dir / SETUP_FILE).read_text(encoding='utf-8'))
            descriptions = json.loads((setup_dir / MODELS_FILE).read_text(encoding='utf-8'))
        except FileNotFoundError:
            raise _Failed('The set-up has been removed by the retention policy — set it up again')
        if not (setup_dir / SOURCE_STORE).is_file():
            raise _Failed('The source store has been removed by the retention policy')

        # The mapping is kept in both of its exchangeable forms, as submitted.
        try:
            mapping = syntax.parse(params.get('umlt') or '')
        except syntax.UmltSyntaxError as exc:
            raise _Failed(f'UMLT, line {exc.line}: {exc.message}')
        (out_dir / MAPPING_TEXT).write_text(syntax.to_hutn(mapping), encoding='utf-8')
        (out_dir / MAPPING_XMI).write_text(xmi.to_xmi(mapping), encoding='utf-8')

        target_model = descriptions['target']
        target_name = target_model['name']
        target_dir = setup_dir / 'models' / 'target'
        store_path = out_dir / TARGET_STORE

        rc, _ = await _step(exec_streamed, conn, settings, job, tools.ili2gpkg_schemaimport_command(
            settings, dbfile=store_path, model=target_name, model_dir=target_dir,
            srs_code=int(setup.get('srs_code') or 2056),
        ), out_dir, timeout, state)
        if rc != 0:
            raise _Failed('ili2gpkg could not derive a table layout from the target model')

        engine_report = out_dir / 'engine-report.json'
        rc, _ = await _step(exec_streamed, conn, settings, job, tools.umlt_engine_command(
            settings, models=setup_dir / MODELS_FILE, mapping=out_dir / MAPPING_TEXT,
            source=setup_dir / SOURCE_STORE, target=store_path, report=engine_report,
        ), out_dir, settings.transform_timeout_seconds, state)
        if rc == 2:
            raise _Failed('The mapping has errors and was not executed — see the log')
        if rc != 0 or not engine_report.is_file():
            raise _Failed('The transformation failed — see the log')
        report: dict[str, Any] = json.loads(engine_report.read_text(encoding='utf-8'))
        engine_report.unlink(missing_ok=True)

        # INTERLIS 1 models are transferred as ITF, everything later as XTF.
        interlis1 = str(target_model.get('ili_version') or '').startswith('1')
        transfer = out_dir / ('target.itf' if interlis1 else 'target.xtf')
        rc, _ = await _step(exec_streamed, conn, settings, job, tools.ili2gpkg_export_command(
            settings, dbfile=store_path, model=target_name, model_dir=target_dir, output=transfer,
        ), out_dir, timeout, state)
        if rc != 0 or not transfer.is_file():
            raise _Failed('The target store could not be written as a transfer file (ili2gpkg --export)')

        if not interlis1:
            # INTERLIS-GML is a second encoding of the same result, derived from the
            # same model. Not every model has one; the transfer file is the result.
            await _step(exec_streamed, conn, settings, job, tools.ili2gpkg_export_command(
                settings, dbfile=store_path, model=target_name, model_dir=target_dir,
                output=out_dir / 'target.gml', iligml=True,
            ), out_dir, timeout, state)

        log_path = out_dir / 'validation.log'
        rc, chunks = await _step(exec_streamed, conn, settings, job,
                                 tools.ilivalidator_model_dir_command(
                                     settings, source=transfer, log_path=log_path,
                                     model_dir=target_dir),
                                 out_dir, settings.validation_timeout_seconds, state)

        report.update({
            'name': params.get('name') or mapping.name,
            'mapping_model': mapping.name,
            'setup_job_id': str(setup_row['id']),
            'source_model': descriptions['source']['name'],
            'target_model': target_name,
            'srs_code': int(setup.get('srs_code') or 2056),
            'transfer_file': transfer.name,
            'validation': _validation_summary(log_path, chunks[1:], rc),
            'source_validation': setup.get('source_validation'),
            'files': sorted(n for n in RESULT_DOWNLOADS if (out_dir / n).is_file()) + [REPORT_FILE],
        })
        (out_dir / REPORT_FILE).write_text(json.dumps(report, ensure_ascii=False, default=str),
                                           encoding='utf-8')
    except _Failed as exc:
        await finish(conn, job_id, 'failed', log_text=f'\n[error] {exc}\n', error=str(exc))
        return
    except asyncio.TimeoutError:
        await finish(conn, job_id, 'failed', error='Timed out')
        return
    except (ValueError, umlt_store.StoreError) as exc:
        await finish(conn, job_id, 'failed', log_text=f'\n[error] {exc}\n', error=str(exc))
        return
    await finish(conn, job_id, 'succeeded', output_path=str(transfer))
