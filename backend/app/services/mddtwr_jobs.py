"""The two ends of the full MDDTWR: other formats in, other formats out.

    ogr_to_interlis   element D, reading: an original dataset in any allowed OGR
                      format becomes a transfer file of a given INTERLIS model
    interlis_to_ogr   element D, writing: the target store of a transformation
                      becomes a dataset in an OGR format again

Between them stands the semantic transformation (umlt_jobs), unchanged: its
set-up reads the transfer file the first job wrote. Together they are the whole
chain of the lecture:

    original data --D--> XTF/ITF --check--> UMLT (E) --> XTF/ITF --check--> --D--> other format

Strictly one-to-one on both ends. The reading side renames (layer -> class,
field -> attribute) and drops what has no place in the model, and it converts
values into the attribute's type — nothing else. It cannot compute, split or
join; that is the semantic transformation's job, and the page says so. The
model has to describe the file (MDDTWR step 3); how well it does is what the
validator reports right after.

Security: the original dataset reaches GDAL only through the same input-driver
allowlist and network-free configuration as the ogr2ogr page (tools.py). A zip
is unpacked here, member by member, never through GDAL's /vsizip. Layer and
field names never reach a command line: the loader reads the staged GeoPackage
with sqlite3, and the export passes only table and column names that ili2db
created, checked against a strict pattern.
"""

from __future__ import annotations

import asyncio
import json
import re
import shutil
import sqlite3
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import asyncpg
from shapely import force_2d

from app.config import Settings
from app.services import tools
from app.services.umlt import model as umlt_model
from app.services.umlt import store as umlt_store
from app.services.umlt.engine import coerce
from app.services.umlt.model import GEOMETRY_KINDS
from app.services.umlt_jobs import (MODEL_SUFFIXES, Exec, Finish, Resolve, _copy_model, _Failed, _step,
                                    _validation_summary)

STAGING = 'staging.gpkg'
STORE = 'interlis.gpkg'
IMPORT_REPORT = 'import.json'
EXPORT_ZIP = 'export.zip'

IMPORT_DOWNLOADS = {
    'source.xtf': 'application/xml', 'source.itf': 'text/plain',
    'validation.log': 'text/plain', IMPORT_REPORT: 'application/json',
}
EXPORT_DOWNLOADS = {EXPORT_ZIP: 'application/zip'}

# What may come out of an uploaded zip. Sidecar files of the allowed drivers,
# nothing executable, no schema documents a GML reader would follow.
ZIP_MEMBERS = {'.shp', '.shx', '.dbf', '.prj', '.cpg', '.qix', '.sbn', '.sbx', '.gpkg', '.geojson',
               '.json', '.fgb', '.csv', '.csvt', '.kml', '.gml', '.gfs', '.dxf', '.gpx'}
ZIP_MAX_MEMBERS = 200
ZIP_MAX_BYTES = 512 * 1024 * 1024
# A file of these suffixes is opened directly; a zip is unpacked first.
DATA_SUFFIXES = {'.gpkg', '.geojson', '.json', '.fgb', '.csv', '.kml', '.gml', '.dxf', '.gpx', '.shp', '.zip'}
_MAIN_ORDER = ('.gpkg', '.geojson', '.json', '.fgb', '.gml', '.kml', '.gpx', '.dxf', '.csv')

MAX_PROBLEMS = 40
MAX_LOG_CHARS = 200_000  # the worker's own limit, applied again when the job ends


# ============================================================ import rules


@dataclass
class ImportRules:
    """What the user said about layers and fields, beyond equal names.

        <layer> -> <Class>
        <layer>.<field> -> <attribute>
        <layer>.geometry -> <attribute>

    Layer names may contain dots ("stzh.poi_bauernhofladen_view"), so a left
    side that is not a whole layer name is split at its last dot.
    """

    classes: dict[str, str] = field(default_factory=dict)              # layer -> class
    fields: dict[str, dict[str, str]] = field(default_factory=dict)    # layer -> field -> attr
    errors: list[str] = field(default_factory=list)


def parse_rules(text: str, layers: list[str]) -> ImportRules:
    rules = ImportRules()
    by_lower = {name.lower(): name for name in layers}
    for number, raw in enumerate((text or '').splitlines(), start=1):
        line = raw.split('!!', 1)[0].split('#', 1)[0].strip()
        if not line:
            continue
        if '->' not in line:
            rules.errors.append(f'line {number}: expected "left -> right"')
            continue
        left, right = (part.strip() for part in line.split('->', 1))
        if not left or not right:
            rules.errors.append(f'line {number}: one side is empty')
            continue
        if left.lower() in by_lower:
            rules.classes[by_lower[left.lower()]] = right
            continue
        layer, dot, name = left.rpartition('.')
        if not dot or layer.lower() not in by_lower:
            rules.errors.append(f'line {number}: "{left}" is not a layer, nor layer.field')
            continue
        rules.fields.setdefault(by_lower[layer.lower()], {})[name.lower()] = right
    return rules


# ================================================================== loader


def _layers(staging: sqlite3.Connection) -> list[tuple[str, str | None]]:
    """(table, geometry column) for every vector or attribute layer of a GeoPackage."""
    geometry = {t: c for t, c in staging.execute(
        'SELECT table_name, column_name FROM gpkg_geometry_columns')}
    return [(t, geometry.get(t)) for (t,) in staging.execute(
        "SELECT table_name FROM gpkg_contents WHERE data_type IN ('features', 'attributes') "
        'ORDER BY table_name')]


def _quote(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def _find_class(model: dict[str, Any], name: str) -> dict[str, Any] | None:
    wanted = name.lower()
    classes = [c for c in model['classes'] if c['kind'] == 'class']
    for key in ('qname', 'name'):
        found = [c for c in classes if c[key].lower() == wanted]
        if len(found) == 1:
            return found[0]
    return None


def load(staging_path: Path, store: umlt_store.Store, model: dict[str, Any], rules_text: str
         ) -> dict[str, Any]:
    """Staged OGR layers -> objects of the model in an ili2db store. Returns the import report."""
    staging = sqlite3.connect(f'{staging_path.as_uri()}?mode=ro', uri=True)
    try:
        layers = _layers(staging)
        rules = parse_rules(rules_text, [t for t, _ in layers])
        report: dict[str, Any] = {'layers': [], 'rule_errors': rules.errors, 'objects': 0}
        tid = 0
        for table, geometry_column in layers:
            entry: dict[str, Any] = {'layer': table, 'class': None, 'read': 0, 'written': 0,
                                     'fields': [], 'ignored': [], 'unfilled': [], 'problems': []}
            report['layers'].append(entry)
            wanted = rules.classes.get(table)
            cls = _find_class(model, wanted) if wanted else (
                _find_class(model, table) or _find_class(model, table.rsplit('.', 1)[-1]))
            if cls is None:
                entry['note'] = (f'no class "{wanted}" in the model' if wanted else
                                 'no class of this name — map it with "layer -> Class"')
                continue
            entry['class'] = cls['qname']
            attributes = {a['name'].lower(): a for a in cls['attributes']}
            explicit = rules.fields.get(table, {})
            columns = [r[1] for r in staging.execute(f'PRAGMA table_info({_quote(table)})')
                       if r[1] != geometry_column and r[1].lower() != 'fid']
            plan: list[tuple[str, dict[str, Any]]] = []
            for column in columns:
                target = explicit.get(column.lower())
                attr = attributes.get((target or column).lower())
                if target and attr is None:
                    entry['problems'].append({'message': f'{column} -> {target}: no such attribute in '
                                                         f'{cls["name"]}', 'count': 1})
                if attr is None or attr['type']['kind'] in GEOMETRY_KINDS:
                    entry['ignored'].append(column)
                    continue
                plan.append((column, attr))
                entry['fields'].append(f'{column} -> {attr["name"]}')
            geometry_attr = None
            if geometry_column:
                named = explicit.get('geometry') or explicit.get(geometry_column.lower())
                candidates = [a for a in cls['attributes'] if a['type']['kind'] in GEOMETRY_KINDS]
                geometry_attr = (attributes.get(named.lower()) if named else
                                 candidates[0] if len(candidates) == 1 else None)
                if geometry_attr is not None:
                    entry['fields'].append(f'(geometry) -> {geometry_attr["name"]}')
                else:
                    entry['ignored'].append('(geometry)')
            filled = {a['name'] for _, a in plan} | ({geometry_attr['name']} if geometry_attr else set())
            entry['unfilled'] = [a['name'] + (' *' if a.get('mandatory') else '')
                                 for a in cls['attributes'] if a['name'] not in filled]

            problems: dict[str, int] = {}
            select = [_quote(c) for c, _ in plan] + ([_quote(geometry_column)] if geometry_attr else [])
            sql = f'SELECT {", ".join(select) or "1"} FROM {_quote(table)}'
            for row in staging.execute(sql):
                entry['read'] += 1
                if report['objects'] >= umlt_store.MAX_OBJECTS:
                    raise umlt_store.StoreError(f'More than {umlt_store.MAX_OBJECTS} objects')
                values: dict[str, Any] = {}
                for (column, attr), raw in zip(plan, row):
                    value, problem = coerce(raw, attr['type'])
                    if problem:
                        key = f'{column} -> {attr["name"]}: {problem}'
                        problems[key] = problems.get(key, 0) + 1
                    values[attr['name']] = value
                if geometry_attr:
                    geom = umlt_store.decode_geometry(row[-1])
                    if geom is not None and geometry_attr['type'].get('dimensions', 2) != 3:
                        geom = force_2d(geom)
                    value, problem = coerce(geom, geometry_attr['type'])
                    if problem:
                        key = f'(geometry) -> {geometry_attr["name"]}: {problem}'
                        problems[key] = problems.get(key, 0) + 1
                    values[geometry_attr['name']] = value
                tid += 1
                store.insert(cls['qname'], str(tid), values)
                entry['written'] += 1
                report['objects'] += 1
            entry['problems'] += [{'message': m, 'count': n} for m, n in
                                  sorted(problems.items(), key=lambda kv: -kv[1])[:MAX_PROBLEMS]]
        store.commit()
        return report
    finally:
        staging.close()


def load_file(staging_path: Path, store_path: Path, model: dict[str, Any], rules_text: str) -> dict[str, Any]:
    """`load` with the store opened and closed here: an sqlite3 connection belongs to
    the thread that opened it, and the job runs the loader off the event loop."""
    store = umlt_store.Store(store_path, model, writable=True)
    try:
        return load(staging_path, store, model, rules_text)
    finally:
        store.close()


# =========================================================== the input file


def unpack(source: Path, into: Path) -> Path:
    """The path GDAL should open: the file itself, or what a zip held."""
    if source.suffix.lower() != '.zip':
        if source.suffix.lower() not in DATA_SUFFIXES:
            raise _Failed(f'{source.suffix or "This file type"} is not a supported original dataset')
        return source
    into.mkdir(parents=True, exist_ok=True)
    total = 0
    try:
        with zipfile.ZipFile(source) as archive:
            members = [m for m in archive.infolist() if not m.is_dir()]
            if len(members) > ZIP_MAX_MEMBERS:
                raise _Failed(f'The zip holds more than {ZIP_MAX_MEMBERS} files')
            for member in members:
                name = Path(member.filename).name  # flattened: no directories, no "..", no drive
                if not name or Path(name).suffix.lower() not in ZIP_MEMBERS:
                    continue
                total += member.file_size
                if total > ZIP_MAX_BYTES:
                    raise _Failed('The zip unpacks to more than 512 MB')
                with archive.open(member) as src, open(into / name, 'wb') as dst:
                    shutil.copyfileobj(src, dst, 1024 * 1024)
    except zipfile.BadZipFile:
        raise _Failed('The upload is not a valid zip file')
    files = sorted(p for p in into.iterdir() if p.is_file())
    if any(p.suffix.lower() == '.shp' for p in files):
        return into  # GDAL opens a folder of shapefiles as one dataset, a layer per file
    for suffix in _MAIN_ORDER:
        found = [p for p in files if p.suffix.lower() == suffix]
        if found:
            return found[0]
    raise _Failed('The zip holds no dataset in a supported format')


# ================================================================== jobs


async def _finish_failed(finish: Finish, conn: asyncpg.Connection, job_id: str, message: str) -> None:
    await finish(conn, job_id, 'failed', log_text=f'\n[error] {message}\n', error=message)


async def run_import(conn: asyncpg.Connection, settings: Settings, job: asyncpg.Record,
                     out_dir: Path, params: dict, *, exec_streamed: Exec, finish: Finish,
                     resolve_source: Resolve) -> None:
    """ogr_to_interlis: original dataset + source model -> validated XTF/ITF."""
    job_id = str(job['id'])
    state: dict[str, bool] = {}
    timeout = settings.job_timeout_seconds
    try:
        model_file = await resolve_source(conn, settings, params.get('source_model') or {})
        data_file = await resolve_source(conn, settings, params.get('original_data') or {})
        if model_file is None or model_file.suffix.lower() not in MODEL_SUFFIXES:
            raise _Failed('No source model (.ili) selected')
        if data_file is None:
            raise _Failed('No original dataset selected')
        dataset = unpack(data_file, out_dir / 'input')

        model_dir = out_dir / 'models' / 'source'
        ili = _copy_model(model_file, model_dir)
        imd = out_dir / 'source.imd'
        rc, _ = await _step(exec_streamed, conn, settings, job, tools.ili2c_output_command(
            settings, model_path=ili, out=imd, kind='IMD16', model_dir=model_dir,
        ), out_dir, timeout, state)
        if rc != 0 or not imd.is_file():
            raise _Failed('The source model does not compile (ili2c) — see the log')
        model = umlt_model.describe_model(imd)
        name = model['name']

        staging = out_dir / STAGING
        rc, _ = await _step(exec_streamed, conn, settings, job, tools.ogr2ogr_stage_command(
            settings, source=dataset, output_path=staging,
        ), out_dir, timeout, state)
        if rc != 0 or not staging.is_file():
            raise _Failed('GDAL could not read the original dataset — see the log')

        srs_code = int(params.get('srs_code') or 2056)
        store_path = out_dir / STORE
        rc, _ = await _step(exec_streamed, conn, settings, job, tools.ili2gpkg_schemaimport_command(
            settings, dbfile=store_path, model=name, model_dir=model_dir, srs_code=srs_code,
        ), out_dir, timeout, state)
        if rc != 0:
            raise _Failed('ili2gpkg could not derive a table layout from the source model')

        report = await asyncio.to_thread(load_file, staging, store_path, model, params.get('rules') or '')
        lines = [f'\n[load] {len(report["layers"])} layer(s), {report["objects"]} object(s) written']
        for layer in report['layers']:
            lines.append(f'[load]   {layer["layer"]} -> {layer["class"] or "(not loaded)"}: '
                         f'{layer["written"]} of {layer["read"]}')
        await conn.execute('UPDATE job SET log = left(log || $2, $3) WHERE id = $1',
                           job_id, '\n'.join(lines) + '\n', MAX_LOG_CHARS)
        if report['objects'] == 0:
            # Saved even so: the layer names in it are what the import rules need.
            report.update({'model': name, 'srs_code': srs_code, 'transfer_file': None,
                           'validation': None, 'files': [IMPORT_REPORT]})
            (out_dir / IMPORT_REPORT).write_text(json.dumps(report, ensure_ascii=False), encoding='utf-8')
            raise _Failed('No object was loaded: no layer matched a class of the model. '
                          'Name the class with "layer -> Class" in the import rules.')

        interlis1 = str(model.get('ili_version') or '').startswith('1')
        transfer = out_dir / ('source.itf' if interlis1 else 'source.xtf')
        rc, _ = await _step(exec_streamed, conn, settings, job, tools.ili2gpkg_export_command(
            settings, dbfile=store_path, model=name, model_dir=model_dir, output=transfer,
        ), out_dir, timeout, state)
        if rc != 0 or not transfer.is_file():
            raise _Failed('ili2gpkg could not write the transfer file — see the log')

        log_path = out_dir / 'validation.log'
        rc, chunks = await _step(exec_streamed, conn, settings, job,
                                 tools.ilivalidator_model_dir_command(
                                     settings, source=transfer, log_path=log_path, model_dir=model_dir),
                                 out_dir, settings.validation_timeout_seconds, state)
        report.update({
            'model': name, 'srs_code': srs_code, 'transfer_file': transfer.name,
            'validation': _validation_summary(log_path, chunks[1:], rc),
            'files': sorted(n for n in IMPORT_DOWNLOADS if (out_dir / n).is_file()) + [IMPORT_REPORT],
        })
        (out_dir / IMPORT_REPORT).write_text(json.dumps(report, ensure_ascii=False, default=str),
                                             encoding='utf-8')
        staging.unlink(missing_ok=True)
        shutil.rmtree(out_dir / 'input', ignore_errors=True)
    except _Failed as exc:
        await _finish_failed(finish, conn, job_id, str(exc))
        return
    except asyncio.TimeoutError:
        await _finish_failed(finish, conn, job_id, f'Timed out after {timeout}s')
        return
    except (FileNotFoundError, ValueError, umlt_store.StoreError, sqlite3.Error) as exc:
        await _finish_failed(finish, conn, job_id, str(exc))
        return
    await finish(conn, job_id, 'succeeded', output_path=str(transfer))


async def run_export(conn: asyncpg.Connection, settings: Settings, job: asyncpg.Record,
                     out_dir: Path, params: dict, *, exec_streamed: Exec, finish: Finish) -> None:
    """interlis_to_ogr: the target store of a transformation -> an OGR format, zipped."""
    job_id = str(job['id'])
    state: dict[str, bool] = {}
    timeout = settings.job_timeout_seconds
    try:
        fmt = params.get('output_format')
        if fmt not in tools.OGR_OUTPUT_FORMATS or fmt == 'PostgreSQL':
            raise _Failed(f'Unsupported output format: {fmt!r}')
        row = await conn.fetchrow(
            "SELECT id, status FROM job WHERE id = $1 AND user_id = $2 AND kind = 'umlt_transform'",
            params.get('result_job_id'), job['user_id'])
        if row is None or row['status'] != 'succeeded':
            raise _Failed('The transformation result is not available (any more)')
        result_dir = Path(settings.data_dir) / 'outputs' / str(row['id'])
        try:
            result = json.loads((result_dir / 'report.json').read_text(encoding='utf-8'))
            setup_dir = Path(settings.data_dir) / 'outputs' / str(result['setup_job_id'])
            models = json.loads((setup_dir / 'models.json').read_text(encoding='utf-8'))
        except (FileNotFoundError, KeyError):
            raise _Failed('The result or its set-up has been removed by the retention policy')
        target_store = result_dir / 'target.gpkg'
        if not target_store.is_file():
            raise _Failed('The target store of this result is gone')

        store = umlt_store.Store(target_store, models['target'])
        try:
            layers = []
            for cls in models['target']['classes']:
                if cls['kind'] != 'class' or not store.has_class(cls['qname']) or not store.count(cls['qname']):
                    continue
                table, columns = store.layout(cls['qname'])
                layers.append((cls['name'], table, columns))
        finally:
            store.close()
        if not layers:
            raise _Failed('The result holds no objects to export')

        export_dir = out_dir / 'export'
        export_dir.mkdir(parents=True, exist_ok=True)
        ext = tools.OGR_OUTPUT_FORMATS[fmt]['ext']
        single_file = fmt == 'GPKG'
        for index, (name, table, columns) in enumerate(layers):
            # Every name is held to an identifier pattern by the command builder
            # (ValueError -> the job fails with that message).
            if fmt in tools.DIRECTORY_FORMATS:
                destination = export_dir
            elif single_file:
                destination = export_dir / f'{models["target"]["name"]}{ext}'
            else:
                destination = export_dir / f'{name}{ext}'
            rc, _ = await _step(exec_streamed, conn, settings, job, tools.ogr2ogr_export_layer_command(
                settings, source=target_store, table=table, layer_name=name,
                columns=[(sql, attr) for sql, attr, _ in columns],
                output_format=fmt, output_path=destination,
                update=(single_file or fmt in tools.DIRECTORY_FORMATS) and index > 0,
            ), out_dir, timeout, state)
            if rc != 0:
                raise _Failed(f'ogr2ogr could not write {name} as {fmt} — see the log')
        archive = shutil.make_archive(str(out_dir / 'export'), 'zip', root_dir=export_dir)
        shutil.rmtree(export_dir, ignore_errors=True)
    except _Failed as exc:
        await _finish_failed(finish, conn, job_id, str(exc))
        return
    except asyncio.TimeoutError:
        await _finish_failed(finish, conn, job_id, f'Timed out after {timeout}s')
        return
    except (FileNotFoundError, ValueError, umlt_store.StoreError) as exc:
        await _finish_failed(finish, conn, job_id, str(exc))
        return
    await finish(conn, job_id, 'succeeded', output_path=archive)
