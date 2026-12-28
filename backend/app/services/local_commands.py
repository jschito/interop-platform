"""A job's command in the form a participant can run on their own machine.

The services of the platform (conversion, INTERLIS import and export, validation)
are front ends over open-source command-line tools. A participant who only ever
presses the button learns the button; one who sees the command behind it can do
the same thing after the course, without the platform. So every such job can be
shown as the command it stands for:

* built by the **same function the worker runs** (job_commands.build_command),
  with stand-in values: the tool's plain name instead of the server's path, the
  public database address instead of the internal one, the participant's own file
  name instead of the upload's storage path, and a placeholder where the password
  would be — the real one never enters this module;
* split into **parts**, each with a key under which the frontend holds the
  explanation in both languages (frontend/src/i18n/local.*.ts);
* with the arguments that only the platform needs — the hardening of ogr2ogr —
  set apart as `platform_parts`: left out of the command to copy, but shown, with
  the reason, because "what a public front end has to add" is part of the lesson.

A flag the catalogue below does not know still appears in the command, just
without an explanation. tests/test_local_commands.py fails in that case, so a
flag added to services/tools.py does not go unexplained by accident.
"""

from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any

from app.config import Settings
from app.security import encrypt_secret
from app.services import job_commands

# What the worker image installs (backend/Dockerfile.worker). The test compares
# these with the Dockerfile, so the versions shown are the versions run.
GDAL_VERSION = '3.10.0'
ILI2PG_VERSION = '5.3.1'
ILIVALIDATOR_VERSION = '1.15.0'

SUPPORTED_KINDS = (
    'ogr2ogr', 'ili2pg_schemaimport', 'ili2pg_import', 'ili2pg_export', 'ilivalidator',
)

# Stand-ins for what only the participant knows. Language-neutral on purpose:
# they are part of a command, and the frontend explains them next to it.
PASSWORD = '<password>'
MODEL_FOLDER = '<model-folder>'
FILE = '<file>'

TOOLS: dict[str, dict[str, str]] = {
    'ogr2ogr': {
        'name': 'ogr2ogr',
        'version': f'GDAL {GDAL_VERSION}',
        'docs_url': 'https://gdal.org/en/stable/programs/ogr2ogr.html',
        'download_url': 'https://gdal.org/en/stable/download.html',
    },
    'ili2pg': {
        'name': 'ili2pg',
        'version': ILI2PG_VERSION,
        'docs_url': 'https://github.com/claeis/ili2db/blob/master/docs/ili2db.rst',
        'download_url': 'https://downloads.interlis.ch/ili2pg/',
    },
    'ilivalidator': {
        'name': 'ilivalidator',
        'version': ILIVALIDATOR_VERSION,
        'docs_url': 'https://github.com/claeis/ilivalidator/blob/master/docs/ilivalidator.rst',
        'download_url': 'https://downloads.interlis.ch/ilivalidator/',
    },
}

_TOOL_OF_KIND = {
    'ogr2ogr': 'ogr2ogr',
    'ili2pg_schemaimport': 'ili2pg',
    'ili2pg_import': 'ili2pg',
    'ili2pg_export': 'ili2pg',
    'ilivalidator': 'ilivalidator',
}

# ---------------------------------------------------------------- catalogues
#
# flag -> (number of values that follow it, explanation key, platform-only?)
# Neighbouring parts with the same key are merged into one, so a family of flags
# that is explained together shares a key (the database connection, the
# CHBase multi-geometries, the two foreign-key flags).

_OGR_FLAGS: dict[str, tuple[int, str, bool]] = {
    '--config': (2, 'ogr.config', True),
    '-if': (1, 'ogr.if', True),
    '-f': (1, 'ogr.f', False),
    '-nlt': (1, 'ogr.nlt', False),
    '-overwrite': (0, 'ogr.overwrite', False),
    '-s_srs': (1, 'ogr.s_srs', False),
    '-t_srs': (1, 'ogr.t_srs', False),
    '-skipfailures': (0, 'ogr.skipfailures', False),
}

# -lco NAME=value: the layer creation option decides the explanation.
_OGR_LCO = {
    'SCHEMA': 'ogr.lco_schema',
    'GEOMETRY_NAME': 'ogr.lco_geometry_name',
}

_ILI2PG_FLAGS: dict[str, tuple[int, str]] = {
    '--dbhost': (1, 'ili2pg.connection'),
    '--dbport': (1, 'ili2pg.connection'),
    '--dbdatabase': (1, 'ili2pg.connection'),
    '--dbusr': (1, 'ili2pg.connection'),
    '--dbpwd': (1, 'ili2pg.connection'),
    '--dbschema': (1, 'ili2pg.dbschema'),
    '--modeldir': (1, 'ili2pg.modeldir'),
    '--schemaimport': (0, 'ili2pg.schemaimport'),
    '--import': (0, 'ili2pg.import'),
    '--export': (0, 'ili2pg.export'),
    '--importTid': (0, 'ili2pg.importTid'),
    '--dataset': (1, 'ili2pg.dataset'),
    '--models': (1, 'ili2pg.models'),
    '--coalesceCatalogueRef': (0, 'ili2pg.coalesceCatalogueRef'),
    '--createNumChecks': (0, 'ili2pg.createNumChecks'),
    '--createUnique': (0, 'ili2pg.createUnique'),
    '--createFk': (0, 'ili2pg.createFk'),
    '--createFkIdx': (0, 'ili2pg.createFk'),
    '--coalesceMultiSurface': (0, 'ili2pg.coalesceMulti'),
    '--coalesceMultiLine': (0, 'ili2pg.coalesceMulti'),
    '--coalesceMultiPoint': (0, 'ili2pg.coalesceMulti'),
    '--coalesceArray': (0, 'ili2pg.coalesceArray'),
    '--beautifyEnumDispName': (0, 'ili2pg.beautifyEnumDispName'),
    '--createGeomIdx': (0, 'ili2pg.createGeomIdx'),
    '--createMetaInfo': (0, 'ili2pg.createMetaInfo'),
    '--expandMultilingual': (0, 'ili2pg.expandMultilingual'),
    '--createTypeConstraint': (0, 'ili2pg.createTypeConstraint'),
    '--createEnumTabsWithId': (0, 'ili2pg.createEnumTabsWithId'),
    '--createTidCol': (0, 'ili2pg.createTidCol'),
    '--smart2Inheritance': (0, 'ili2pg.smart2Inheritance'),
    '--strokeArcs': (0, 'ili2pg.strokeArcs'),
    '--createBasketCol': (0, 'ili2pg.createBasketCol'),
    '--defaultSrsAuth': (1, 'ili2pg.defaultSrs'),
    '--defaultSrsCode': (1, 'ili2pg.defaultSrs'),
    '--preScript': (1, 'ili2pg.scripts'),
    '--postScript': (1, 'ili2pg.scripts'),
    '--createNlsTab': (0, 'ili2pg.createNlsTab'),
    '--iliMetaAttrs': (1, 'ili2pg.iliMetaAttrs'),
}

_ILIVALIDATOR_FLAGS: dict[str, tuple[int, str]] = {
    '--modeldir': (1, 'iliv.modeldir'),
    '--log': (1, 'iliv.log'),
    '--models': (1, 'iliv.models'),
    '--config': (1, 'iliv.config'),
}


def explanation_keys() -> set[str]:
    """Every key this module can emit — what the frontend has to have a text for."""
    keys = {key for _, key, _ in _OGR_FLAGS.values()}
    keys |= set(_OGR_LCO.values())
    keys |= {'ogr.program', 'ogr.dst', 'ogr.dst_pg', 'ogr.src', 'ogr.layer'}
    keys |= {key for _, key in _ILI2PG_FLAGS.values()}
    keys |= {'java.program', 'ili2pg.jar', 'ili2pg.file'}
    keys |= {key for _, key in _ILIVALIDATOR_FLAGS.values()}
    keys |= {'iliv.heap', 'iliv.jar', 'iliv.file'}
    return keys


# ------------------------------------------------------------------ building


def _base_name(name: str | None) -> str:
    """The bare file name of whatever the browser or the database calls the file."""
    if not name:
        return FILE
    # An upload's original name can come from either kind of machine.
    base = PureWindowsPath(PurePosixPath(name).name).name
    return base or FILE


def _portable_settings(settings: Settings) -> Settings:
    """The settings as they would be on the participant's machine: tools by their
    plain names, the database at its public address, models in a folder of theirs."""
    return settings.model_copy(update={
        'ogr2ogr_bin': 'ogr2ogr',
        'java_bin': 'java',
        'ili2pg_jar': f'ili2pg-{ILI2PG_VERSION}.jar',
        'ilivalidator_jar': f'ilivalidator-{ILIVALIDATOR_VERSION}.jar',
        'course_material_dir': MODEL_FOLDER,
        'course_db_internal_host': settings.course_db_public_host,
        'course_db_internal_port': settings.course_db_public_port,
    })


def _stand_in_seat(settings: Settings, seat: Any | None) -> dict[str, Any] | None:
    """The seat with a placeholder where its password is. build_command decrypts
    whatever it is handed, so the placeholder is encrypted like a password would
    be; the stored password is never read here."""
    if seat is None:
        return None
    return {
        'db_role': seat['db_role'],
        'seat_no': seat['seat_no'],
        'seat_pad': seat['seat_pad'],
        'schema_suffixes': list(seat['schema_suffixes']),
        'db_password_enc': encrypt_secret(settings, PASSWORD),
    }


def portable_command(
    settings: Settings, kind: str, params: dict[str, Any], seat: Any | None,
    file_name: str | None,
) -> list[str]:
    """The argument list of the job, built by the worker's own function.

    Raises ValueError for the same reasons the job itself would fail before it
    starts: no seat where one is needed, a schema that is not the caller's, an
    output format that is not offered.
    """
    if kind not in SUPPORTED_KINDS:
        raise ValueError(f'No local equivalent for job kind {kind!r}')
    needs_file = kind in ('ogr2ogr', 'ili2pg_import', 'ilivalidator')
    source = Path(_base_name(file_name)) if needs_file else None
    try:
        cmd, _ = job_commands.build_command(
            _portable_settings(settings),
            {'kind': kind, 'params': dict(params)},
            _stand_in_seat(settings, seat),
            source,
            Path(''),
        )
    except KeyError as exc:
        raise ValueError(f'Missing parameter: {exc.args[0]}') from exc
    return cmd


# ---------------------------------------------------------------- annotating


def _part(args: list[str], key: str | None, platform: bool = False) -> dict[str, Any]:
    return {'args': args, 'key': key, 'platform': platform}


def _merge(parts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Neighbours that share an explanation become one part."""
    merged: list[dict[str, Any]] = []
    for part in parts:
        last = merged[-1] if merged else None
        if last and part['key'] and last['key'] == part['key'] \
                and last['platform'] == part['platform']:
            last['args'] = last['args'] + part['args']
        else:
            merged.append(dict(part))
    return merged


def _annotate_ogr(cmd: list[str]) -> list[dict[str, Any]]:
    parts = [_part([cmd[0]], 'ogr.program')]
    positional = 0
    i = 1
    while i < len(cmd):
        token = cmd[i]
        if token == '-lco' and i + 1 < len(cmd):
            name = cmd[i + 1].split('=', 1)[0]
            parts.append(_part(cmd[i:i + 2], _OGR_LCO.get(name)))
            i += 2
        elif token in _OGR_FLAGS:
            arity, key, platform = _OGR_FLAGS[token]
            parts.append(_part(cmd[i:i + 1 + arity], key, platform))
            i += 1 + arity
        elif token.startswith('-'):
            parts.append(_part([token], None))
            i += 1
        else:
            # ogr2ogr's own order: destination, source, then the layers to take.
            if positional == 0:
                key = 'ogr.dst_pg' if token.startswith('PG:') else 'ogr.dst'
            elif positional == 1:
                key = 'ogr.src'
            else:
                key = 'ogr.layer'
            parts.append(_part([token], key))
            positional += 1
            i += 1
    return _merge(parts)


def _annotate_java(cmd: list[str], flags: dict[str, tuple[int, str]], prefix: str,
                   ) -> list[dict[str, Any]]:
    """ili2pg and ilivalidator: `java [-Xmx…] -jar <tool>.jar --flag [value] … [file]`."""
    parts = [_part([cmd[0]], 'java.program')]
    i = 1
    while i < len(cmd):
        token = cmd[i]
        name = token.split('=', 1)[0]
        if token.startswith('-Xmx'):
            parts.append(_part([token], f'{prefix}.heap'))
            i += 1
        elif token == '-jar' and i + 1 < len(cmd):
            parts.append(_part(cmd[i:i + 2], f'{prefix}.jar'))
            i += 2
        elif name in flags:
            # "--createBasketCol=true" carries its value in the same token.
            arity, key = flags[name]
            arity = 0 if '=' in token else arity
            parts.append(_part(cmd[i:i + 1 + arity], key))
            i += 1 + arity
        elif token.startswith('-'):
            parts.append(_part([token], None))
            i += 1
        else:
            parts.append(_part([token], f'{prefix}.file'))
            i += 1
    return _merge(parts)


def annotate(kind: str, cmd: list[str]) -> list[dict[str, Any]]:
    tool = _TOOL_OF_KIND[kind]
    if tool == 'ogr2ogr':
        return _annotate_ogr(cmd)
    if tool == 'ili2pg':
        return _annotate_java(cmd, _ILI2PG_FLAGS, 'ili2pg')
    return _annotate_java(cmd, _ILIVALIDATOR_FLAGS, 'iliv')


def local_command(
    settings: Settings, kind: str, params: dict[str, Any], seat: Any | None,
    file_name: str | None,
) -> dict[str, Any]:
    """What the frontend shows: the tool, the command to copy, and what the
    platform adds to it."""
    parts = annotate(kind, portable_command(settings, kind, params, seat, file_name))
    return {
        'kind': kind,
        'tool': TOOLS[_TOOL_OF_KIND[kind]],
        'parts': [p for p in parts if not p['platform']],
        'platform_parts': [p for p in parts if p['platform']],
        'placeholders': sorted({
            token for p in parts for token in (PASSWORD, MODEL_FOLDER, FILE)
            if any(token in arg for arg in p['args'])
        }),
    }
