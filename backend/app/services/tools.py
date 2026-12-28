"""Command construction for ogr2ogr and ili2pg.

Every command is built as an **argument list** and executed without a shell, so a
filename or model name can never become a shell metacharacter. Nothing in this
module interpolates user input into a string that is later parsed.
"""

import sys
import re
from pathlib import Path

from app.config import Settings

# Output formats offered in the UI. An allowlist rather than "whatever GDAL has":
# some drivers write to arbitrary paths or open network connections.
OGR_OUTPUT_FORMATS: dict[str, dict[str, str]] = {
    'GPKG':          {'label': 'GeoPackage',            'ext': '.gpkg'},
    'ESRI Shapefile': {'label': 'Shapefile (zipped)',   'ext': ''},
    'GeoJSON':       {'label': 'GeoJSON',               'ext': '.geojson'},
    'FlatGeobuf':    {'label': 'FlatGeobuf',            'ext': '.fgb'},
    'CSV':           {'label': 'CSV',                   'ext': '.csv'},
    'KML':           {'label': 'KML',                   'ext': '.kml'},
    'GML':           {'label': 'GML',                   'ext': '.gml'},
    'DXF':           {'label': 'DXF',                   'ext': '.dxf'},
    'GPX':           {'label': 'GPX',                   'ext': '.gpx'},
    'PostgreSQL':    {'label': 'PostGIS (your schema)', 'ext': ''},
}

# Formats that write a directory rather than a single file.
DIRECTORY_FORMATS = {'ESRI Shapefile'}

# Input drivers a participant is allowed to convert *from*. This is the security
# boundary that stops an uploaded file being interpreted as one of GDAL's
# path-following drivers: a VRT with <SrcDataSource>/etc/passwd</SrcDataSource>
# (verified to leak the file), or a driver that dereferences /vsicurl URLs and
# turns the worker into an SSRF proxy. GDAL auto-detects by *content*, so the
# uploaded extension is no protection — the allowlist is applied with ogr2ogr's
# own `-if`, and anything not on it (VRT, PG, the /vsi* virtual filesystems)
# simply will not open.
ALLOWED_INPUT_DRIVERS = (
    'GPKG', 'ESRI Shapefile', 'GeoJSON', 'GeoJSONSeq', 'FlatGeobuf',
    'CSV', 'KML', 'LIBKML', 'GML', 'DXF', 'GPX',
)

# GDAL config passed to every conversion. Belt to the allowlist's braces: even a
# permitted driver that tries to reach the network (a GML with a remote schema,
# an xlink href) is denied, so a conversion can only ever touch the file it was
# given.
_GDAL_SAFE_CONFIG = [
    '--config', 'CPL_VSIL_CURL_ALLOWED_EXTENSIONS', 'none',
    '--config', 'GDAL_HTTP_CONNECTTIMEOUT', '1',
    '--config', 'OGR_ENABLE_PARTIAL_REPROJECTION', 'FALSE',
]


def ogr2ogr_command(
    settings: Settings,
    *,
    source: Path,
    output_format: str,
    output_path: Path,
    source_srs: str | None = None,
    target_srs: str | None = None,
    layers: list[str] | None = None,
    pg_dsn: str | None = None,
    pg_schema: str | None = None,
) -> list[str]:
    if output_format not in OGR_OUTPUT_FORMATS:
        raise ValueError(f'Unsupported output format: {output_format!r}')

    if output_format == 'PostgreSQL':
        if not pg_dsn or not pg_schema:
            raise ValueError('PostgreSQL output needs a DSN and a target schema')
        destination = pg_dsn
    else:
        destination = str(output_path)

    cmd = [settings.ogr2ogr_bin, *_GDAL_SAFE_CONFIG]
    for driver in ALLOWED_INPUT_DRIVERS:
        cmd += ['-if', driver]
    cmd += ['-f', output_format, destination, str(source)]

    if output_format == 'PostgreSQL':
        cmd += ['-lco', f'SCHEMA={pg_schema}', '-lco', 'GEOMETRY_NAME=geom', '-nlt', 'PROMOTE_TO_MULTI']
        # Without this, re-running a conversion fails on the second attempt, which
        # is exactly what a participant does while experimenting.
        cmd += ['-overwrite']

    if source_srs:
        cmd += ['-s_srs', source_srs]
    if target_srs:
        cmd += ['-t_srs', target_srs]

    # Keep going past a single bad geometry — a teaching dataset is rarely clean,
    # and a partial result with warnings in the log teaches more than a hard stop.
    cmd += ['-skipfailures']

    for layer in layers or []:
        # A layer name that begins with '-' would be parsed as an ogr2ogr option
        # (argument injection). schemas.Ogr2OgrRequest already rejects these, but
        # command construction is the wrong place to trust that it did.
        if layer.startswith('-'):
            raise ValueError(f'Invalid layer name: {layer!r}')
        cmd.append(layer)

    return cmd


def ogr2ogr_stage_command(settings: Settings, *, source: Path, output_path: Path) -> list[str]:
    """An original dataset, whatever its format, as a GeoPackage the loader can read.

    Same input-driver allowlist and network-free configuration as every other
    conversion. Nothing is reprojected: the coordinates stay as they are, and the
    model's coordinate domain says whether they fit.
    """
    cmd = [settings.ogr2ogr_bin, *_GDAL_SAFE_CONFIG]
    for driver in ALLOWED_INPUT_DRIVERS:
        cmd += ['-if', driver]
    cmd += ['-f', 'GPKG', str(output_path), str(source),
            '-lco', 'GEOMETRY_NAME=geom', '-lco', 'FID=fid', '-skipfailures']
    return cmd


_IDENT = re.compile(r'^[A-Za-z_][A-Za-z0-9_]{0,62}$')


def ogr2ogr_export_layer_command(
    settings: Settings, *, source: Path, table: str, layer_name: str,
    columns: list[tuple[str, str]], output_format: str, output_path: Path, update: bool = False,
) -> list[str]:
    """One class of a target store -> one layer of an OGR format.

    `columns` pairs the SQL name ili2db gave an attribute with its name in the
    model; the layer gets the model's names, and the T_Id/T_Ili_Tid bookkeeping
    stays behind. This is the one place an SQL statement is built — from names
    the compiler and ili2db produced, never from user input, and each is held
    to a strict identifier pattern here as well as by the caller.
    """
    if output_format not in OGR_OUTPUT_FORMATS or output_format == 'PostgreSQL':
        raise ValueError(f'Unsupported output format: {output_format!r}')
    names = [table, layer_name, *(n for pair in columns for n in pair)]
    if not columns or not all(_IDENT.match(n) for n in names):
        raise ValueError(f'Invalid name among {names!r}')
    select = ', '.join(f'"{sql}" AS "{name}"' for sql, name in columns)
    cmd = [settings.ogr2ogr_bin, *_GDAL_SAFE_CONFIG, '-if', 'GPKG', '-f', output_format]
    if update:
        cmd.append('-update')
    cmd += [str(output_path), str(source), '-sql', f'SELECT {select} FROM "{table}"',
            '-nln', layer_name]
    return cmd


def ogrinfo_command(settings: Settings, source: Path) -> list[str]:
    return [settings.ogrinfo_bin, '-al', '-so', '-json', str(source)]


def _ili2pg_base(settings: Settings, *, db_host: str, db_port: int, db_name: str,
                 db_user: str, db_password: str, db_schema: str) -> list[str]:
    return [
        settings.java_bin, '-jar', settings.ili2pg_jar,
        '--dbhost', db_host,
        '--dbport', str(db_port),
        '--dbdatabase', db_name,
        '--dbusr', db_user,
        '--dbpwd', db_password,
        '--dbschema', db_schema,
        # The course material directory comes first, so the .ili files shipped in
        # shared_data/ — and any model a participant writes themselves, which is a
        # normal exercise — resolve without a round trip to the public repository.
        # The defaults are kept after it so published models still work.
        '--modeldir', f'{settings.course_material_dir};%ILI_FROM_DB;http://models.interlis.ch/',
    ]


def ili2pg_schemaimport_command(
    settings: Settings, *, db_host: str, db_port: int, db_name: str, db_user: str,
    db_password: str, db_schema: str, model: str, srs_code: int = 2056,
) -> list[str]:
    """Step 1 of the legacy import.

    The flag set is carried over verbatim from
    scripts/import_data_to_schema.bat:139-145 — it is the combination that produces
    the table layout the course exercises expect, so it must not drift.
    """
    return _ili2pg_base(
        settings, db_host=db_host, db_port=db_port, db_name=db_name,
        db_user=db_user, db_password=db_password, db_schema=db_schema,
    ) + [
        '--schemaimport',
        '--coalesceCatalogueRef', '--createNumChecks', '--createUnique',
        '--createFk', '--createFkIdx',
        '--coalesceMultiSurface', '--coalesceMultiLine', '--coalesceMultiPoint',
        '--coalesceArray',
        '--beautifyEnumDispName', '--createGeomIdx', '--createMetaInfo',
        '--expandMultilingual',
        '--createTypeConstraint', '--createEnumTabsWithId', '--createTidCol',
        '--smart2Inheritance',
        '--strokeArcs', '--createBasketCol=true',
        '--defaultSrsAuth', 'EPSG', '--defaultSrsCode', str(srs_code),
        '--preScript', 'NULL', '--postScript', 'NULL',
        '--createNlsTab', '--iliMetaAttrs', 'NULL',
        '--models', model,
    ]


def ili2pg_import_command(
    settings: Settings, *, db_host: str, db_port: int, db_name: str, db_user: str,
    db_password: str, db_schema: str, dataset: str, source: Path,
) -> list[str]:
    """Steps 2 and 3: catalogue / inventory data into an existing schema."""
    return _ili2pg_base(
        settings, db_host=db_host, db_port=db_port, db_name=db_name,
        db_user=db_user, db_password=db_password, db_schema=db_schema,
    ) + [
        '--import', '--importTid',
        '--dataset', dataset,
        '--iliMetaAttrs', 'NULL',
        str(source),
    ]


def ili2pg_export_command(
    settings: Settings, *, db_host: str, db_port: int, db_name: str, db_user: str,
    db_password: str, db_schema: str, model: str, dataset: str | None, output: Path,
) -> list[str]:
    """Export a schema back to INTERLIS transfer format — the round trip that makes
    the interoperability point in class."""
    cmd = _ili2pg_base(
        settings, db_host=db_host, db_port=db_port, db_name=db_name,
        db_user=db_user, db_password=db_password, db_schema=db_schema,
    ) + ['--export', '--models', model]
    if dataset:
        cmd += ['--dataset', dataset]
    cmd.append(str(output))
    return cmd


# ------------------------------------------------------------ ilivalidator


def ilivalidator_command(
    settings: Settings,
    *,
    source: Path,
    log_path: Path,
    models: str | None = None,
    config: Path | None = None,
) -> list[str]:
    """Validate a transfer file against its INTERLIS model.

    No database is involved: this checks the *file*, which is why it is the one
    job kind that works before a participant has claimed a seat.

    `--models` is optional on purpose. ilivalidator reads the model name out of
    the file header itself; passing one only helps when the header is wrong,
    which is itself a finding worth seeing.
    """
    cmd = [
        settings.java_bin,
        f'-Xmx{settings.ilivalidator_heap_mb}m',
        '-jar', settings.ilivalidator_jar,
        # Same resolution chain as ili2pg: course material first so a model a
        # participant wrote themselves wins, then the public repository.
        '--modeldir', f'{settings.course_material_dir};http://models.interlis.ch/',
        # A file copy of the log as well as stdout: the parser reads stdout, and
        # this is what the participant downloads.
        '--log', str(log_path),
    ]
    if models:
        cmd += ['--models', models]
    if config is not None:
        cmd += ['--config', str(config)]
    cmd.append(str(source))
    return cmd


# ------------------------------------------------------------ ili2c / ili2py


def ili2c_imd16_command(settings: Settings, *, model_path: Path, out_imd: Path) -> list[str]:
    """Compile an INTERLIS model to the IlisMeta16 metamodel (.imd).

    That metamodel — not the .ili — is what ili2py reads. `--modeldir` points at
    the course material first so a model that imports another shipped model
    resolves offline, then the public repository as a fallback.
    """
    return [
        settings.java_bin, '-jar', settings.ili2c_jar,
        '-oIMD16', '--out', str(out_imd),
        '--modeldir', f'{settings.course_material_dir};http://models.interlis.ch/',
        str(model_path),
    ]


def ili2py_diagram_command(
    settings: Settings, *, imd_path: Path, out_dir: Path, models: str | None = None
) -> list[str]:
    """Render an IMD16 metamodel to a mermaid class diagram.

    ili2py writes `<out_dir>/mermaid/diagram.md`. `--models` filters the diagram
    to the named model(s); left off, the whole tree is drawn.
    """
    cmd = [
        settings.ili2py_bin, 'diagram',
        '-i', str(imd_path),
        '-o', str(out_dir),
        '-f', 'mermaid',
        '-n', 'diagram',
    ]
    if models:
        cmd += ['-m', models]
    return cmd


# ------------------------------------------------- semantic transformation
#
# The UMLT pipeline (services/umlt) keeps data in a GeoPackage working store on
# both sides of the transformation. ili2gpkg is the same ili2db as ili2pg with a
# file behind it instead of a server, which is exactly what is wanted here: no
# seat, no schema, nothing shared between the jobs of two participants.


def _model_dirs(settings: Settings, model_dir: Path) -> str:
    """Where a model is looked up by name: the job's own copy first.

    Each side of a transformation gets its own directory with exactly one model
    file in it. An uploaded model must win over a course model of the same
    name, and the source and the target model may legitimately carry the same
    name in two versions.
    """
    return f'{model_dir};{settings.course_material_dir};http://models.interlis.ch/'


def ili2c_output_command(
    settings: Settings, *, model_path: Path, out: Path, kind: str, model_dir: Path,
) -> list[str]:
    """Compile a model and write one derived artefact.

    IMD16  the compiled model itself (IlisMeta16) — what the editor reads
    UML    the model as UML2/XMI — what mdWFS DescribeFeatureType hands out
    """
    if kind not in ('IMD16', 'UML'):
        raise ValueError(f'Unsupported ili2c output: {kind!r}')
    return [
        settings.java_bin, '-jar', settings.ili2c_jar,
        f'-o{kind}', '--out', str(out),
        '--modeldir', _model_dirs(settings, model_dir),
        str(model_path),
    ]


# One flag set for both sides, so the source and the target store are laid out
# by the same rules:
#   --strokeArcs      arcs become line segments; the engine computes with
#                     straight geometry only
#   --createTidCol    keeps the transfer identifier beside the internal T_Id
#   --createMetaInfo  writes the T_ILI2DB_* tables the store reads its mapping from
#   --sqlEnableNull   no NOT NULL constraints: an incomplete mapping must yield a
#                     result the validator can judge, not an INSERT that fails
# Deliberately absent: --createGeomIdx. Its R-tree triggers call SpatiaLite
# functions, and the engine writes with plain SQLite.
_ILI2GPKG_LAYOUT = ['--strokeArcs', '--createTidCol', '--createMetaInfo', '--sqlEnableNull']


def _ili2gpkg_base(settings: Settings, *, dbfile: Path, model_dir: Path) -> list[str]:
    return [
        settings.java_bin, f'-Xmx{settings.ili2gpkg_heap_mb}m', '-jar', settings.ili2gpkg_jar,
        '--dbfile', str(dbfile),
        '--modeldir', _model_dirs(settings, model_dir),
    ]


def ili2gpkg_schemaimport_command(
    settings: Settings, *, dbfile: Path, model: str, model_dir: Path, srs_code: int = 2056,
    baskets: bool = False,
) -> list[str]:
    """Derive the tables of a working store from the compiled model.

    `baskets` adds a basket column (--createBasketCol). A model whose topics
    extend other topics (ISOS_V2) cannot be imported without it — ili2db says
    "requires column T_basket". It is used for the SOURCE store, which only ili2db
    fills; the stores this service writes itself (target, MDDTWR) stay without,
    because an object without a basket would not be exported.
    """
    return _ili2gpkg_base(settings, dbfile=dbfile, model_dir=model_dir) + [
        '--schemaimport', *_ILI2GPKG_LAYOUT, *(['--createBasketCol'] if baskets else []),
        '--defaultSrsAuth', 'EPSG', '--defaultSrsCode', str(srs_code),
        '--models', model,
    ]


def ili2gpkg_import_command(
    settings: Settings, *, dbfile: Path, model: str, model_dir: Path, source: Path,
) -> list[str]:
    """Transfer file -> working store: the one-to-one processor, reading.

    Validation is off on purpose. Whether the source data fit their model is
    established separately by ilivalidator and shown in the report; a dataset
    with a flaw should still be transformable, because finding out what the
    flaw does to the result is part of the exercise. For the same reason a
    reference to an object in another file is not fatal: KGS refers to its
    object-type catalogue, which is a file of its own (--skipReferenceErrors).
    """
    return _ili2gpkg_base(settings, dbfile=dbfile, model_dir=model_dir) + [
        '--import', '--strokeArcs', '--importTid', '--disableValidation', '--skipReferenceErrors',
        '--models', model,
        str(source),
    ]


def ili2gpkg_export_command(
    settings: Settings, *, dbfile: Path, model: str, model_dir: Path, output: Path,
    iligml: bool = False,
) -> list[str]:
    """Working store -> transfer file: the one-to-one processor, writing.

    The format follows the output name: .xtf, .itf (INTERLIS 1 models), or .gml —
    INTERLIS-GML after eCH-0118-2.0 with `iligml`. Validation is off here as
    well: the result is validated by ilivalidator as a step of its own, with a
    report, rather than by an export that simply refuses.
    """
    cmd = _ili2gpkg_base(settings, dbfile=dbfile, model_dir=model_dir) + [
        '--export', '--strokeArcs', '--exportTid', '--disableValidation',
        '--models', model,
    ]
    if iligml:
        cmd.append('--ILIGML20')
    cmd.append(str(output))
    return cmd


def ilivalidator_model_dir_command(
    settings: Settings, *, source: Path, log_path: Path, model_dir: Path,
) -> list[str]:
    """ilivalidator with the model directory of a job in front of the usual chain."""
    return [
        settings.java_bin, f'-Xmx{settings.ilivalidator_heap_mb}m',
        '-jar', settings.ilivalidator_jar,
        '--modeldir', _model_dirs(settings, model_dir),
        '--log', str(log_path),
        str(source),
    ]


def umlt_engine_command(
    settings: Settings, *, models: Path, mapping: Path, source: Path, target: Path, report: Path,
) -> list[str]:
    """Run the UMLT engine as a process of its own.

    It is this application's own code, but it is started like every other tool:
    with a timeout that can actually kill it, without the application's secrets
    in its environment, and with its output streamed into the job log.
    """
    # The worker's own interpreter, so the engine runs on exactly the packages
    # the worker was built with; and by path, because a tool is started in its
    # job directory, from where the package `app` would not be found by name.
    script = Path(__file__).resolve().parent / 'umlt' / 'cli.py'
    return [
        sys.executable, str(script),
        '--models', str(models), '--mapping', str(mapping),
        '--source', str(source), '--target', str(target), '--report', str(report),
    ]


def redact(cmd: list[str]) -> str:
    """Render a command for the job log with the password removed.

    The log is shown to the participant and kept in the database; the seat password
    must not travel into either.
    """
    out: list[str] = []
    skip_next = False
    for i, part in enumerate(cmd):
        if skip_next:
            out.append('********')
            skip_next = False
            continue
        if part in ('--dbpwd', '-pwd'):
            out.append(part)
            skip_next = True
            continue
        # ogr2ogr's PostgreSQL DSN carries the password inline.
        if part.startswith('PG:'):
            out.append('PG:<connection hidden>')
            continue
        out.append(part)
    return ' '.join(out)
