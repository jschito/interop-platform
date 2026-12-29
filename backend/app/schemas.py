from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

# --------------------------------------------------------------- auth


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)
    display_name: str = Field(default='', max_length=120)
    # Self-registration is only possible together with a course enrollment key;
    # there is no open sign-up (see docs/ARCHITECTURE.md §7).
    course_code: str
    enrollment_key: str
    # The terms of use must be accepted to register. Defaults to False so a client
    # that does not know the field is refused instead of being taken to have agreed.
    accept_terms: bool = False


class UserOut(BaseModel):
    id: str
    email: str
    display_name: str
    role: str
    # True when the account has accepted the terms of use in their current version.
    terms_accepted: bool = False
    terms_version: str = ''
    # How this platform runs: 'local' (one person, no sign-in) or 'course'.
    mode: str = 'course'


class PasswordChange(BaseModel):
    current_password: str
    new_password: str = Field(min_length=12, max_length=128)


# ------------------------------------------------------------- courses


class CourseCreate(BaseModel):
    code: str = Field(pattern=r'^[a-z][a-z0-9_]{1,30}$')
    title: str = Field(min_length=1, max_length=200)
    description: str = ''
    seat_count: int = Field(ge=1, le=200)
    seat_pad: int = Field(default=2, ge=1, le=4)
    schema_suffixes: list[str] = Field(default_factory=lambda: ['kgs', 'isos', 'result'])
    starts_on: date
    ends_on: date
    # 70 days: an autumn-semester course ends before Christmas, but the exams
    # are in February — the accounts have to survive the revision period.
    grace_days: int = Field(default=70, ge=0, le=365)
    # Omit to create a course whose seats only an instructor can hand out.
    enrollment_key: str | None = Field(default=None, min_length=6, max_length=128)

    @field_validator('schema_suffixes')
    @classmethod
    def _valid_suffixes(cls, v: list[str]) -> list[str]:
        import re

        if not v:
            raise ValueError('at least one schema suffix is required')
        for s in v:
            if not re.match(r'^[a-z][a-z0-9_]{0,20}$', s):
                raise ValueError(f'invalid schema suffix: {s!r}')
        return v

    @field_validator('ends_on')
    @classmethod
    def _end_after_start(cls, v: date, info) -> date:
        starts = info.data.get('starts_on')
        if starts and v < starts:
            raise ValueError('ends_on must not be before starts_on')
        return v


class CourseUpdate(BaseModel):
    """A partial change; omitted fields stay as they are.

    Code, seat count and schema suffixes are not here on purpose: they are baked
    into role and schema names that participants already use in QGIS.
    """

    title: str | None = Field(default=None, min_length=1, max_length=200)
    starts_on: date | None = None
    ends_on: date | None = None
    grace_days: int | None = Field(default=None, ge=0, le=365)
    is_open: bool | None = None
    # Omit to keep the key; an empty string removes it (no self-registration);
    # anything else replaces it.
    enrollment_key: str | None = Field(default=None, max_length=128)

    @field_validator('enrollment_key')
    @classmethod
    def _key_length(cls, v: str | None) -> str | None:
        if v and len(v) < 6:
            raise ValueError('the enrollment key needs at least 6 characters')
        return v


class CourseOut(BaseModel):
    id: str
    code: str
    title: str
    description: str
    seat_count: int
    seat_pad: int
    schema_suffixes: list[str]
    starts_on: date
    ends_on: date
    grace_days: int
    is_open: bool
    has_enrollment_key: bool
    seats_claimed: int = 0
    created_at: datetime


class SeatOut(BaseModel):
    id: str
    seat_no: int
    db_role: str
    claimed_by_email: str | None = None
    claimed_at: datetime | None = None


class SeatCredentials(BaseModel):
    """Everything a participant needs to point QGIS at the server."""

    db_role: str
    db_password: str
    host: str
    port: int
    database: str
    sslmode: str = 'require'
    schemas: list[str]
    # Ready to paste into psql / a QGIS connection dialog.
    psql_command: str
    connection_uri: str


class ClaimSeatRequest(BaseModel):
    course_code: str
    enrollment_key: str


# ---------------------------------------------------------------- jobs

JobKind = Literal[
    'ogr2ogr', 'ili2pg_schemaimport', 'ili2pg_import', 'ili2pg_export', 'ilivalidator',
    'ili2py_diagram', 'umlt_setup', 'umlt_transform', 'ogr_to_interlis', 'interlis_to_ogr',
]


# INTERLIS/GDAL identifiers reach an external tool as command-line arguments.
# They are already passed as an argument *list* (never a shell string), so the
# remaining risk is a value that begins with '-' being read as an option. These
# patterns forbid that and keep the values to the characters real model, dataset
# and layer names use.
_LAYER_RE = r'^[A-Za-z0-9_][A-Za-z0-9_.\- ]{0,120}$'
_MODEL_RE = r'^[A-Za-z0-9_][A-Za-z0-9_.,; ]{0,200}$'
_DATASET_RE = r'^[A-Za-z0-9_][A-Za-z0-9_.\- ]{0,200}$'


class Ogr2OgrRequest(BaseModel):
    upload_id: str
    output_format: str
    output_name: str = Field(default='converted', max_length=80, pattern=r'^[A-Za-z0-9._-]+$')
    source_srs: str | None = Field(default=None, pattern=r'^EPSG:\d{4,6}$')
    target_srs: str | None = Field(default=None, pattern=r'^EPSG:\d{4,6}$')
    # At most a handful of layers, each a plain name — never an option.
    layers: list[str] = Field(default_factory=list, max_length=50)
    # Writes into the caller's own course schema instead of a file.
    to_postgis_schema: str | None = None

    @field_validator('layers')
    @classmethod
    def _valid_layers(cls, v: list[str]) -> list[str]:
        import re

        for layer in v:
            if not re.match(_LAYER_RE, layer):
                raise ValueError(f'invalid layer name: {layer!r}')
        return v


class Ili2pgSchemaImportRequest(BaseModel):
    """Mirrors scripts/import_data_to_schema.bat step 1."""

    model: str = Field(max_length=200, pattern=_MODEL_RE)
    target_schema: str
    srs_code: int = Field(default=2056, ge=1024, le=999999)


class Ili2pgImportRequest(BaseModel):
    """Steps 2 and 3: catalogue and inventory into an existing schema."""

    target_schema: str
    dataset: str = Field(max_length=200, pattern=_DATASET_RE)
    # Either a file the user uploaded, or one of the shipped course datasets.
    upload_id: str | None = None
    material_key: str | None = None


class Ili2pyDiagramRequest(BaseModel):
    """Render an INTERLIS model (.ili) as a UML class diagram (Exercise Series O / B)."""

    upload_id: str | None = None
    material_key: str | None = None
    # Optional filter: only draw the named model(s). Same charset as other model names.
    models: str | None = Field(default=None, max_length=200, pattern=_MODEL_RE)


class Ili2pgExportRequest(BaseModel):
    source_schema: str
    model: str = Field(max_length=200, pattern=_MODEL_RE)
    dataset: str | None = Field(default=None, max_length=200, pattern=_DATASET_RE)
    output_name: str = Field(default='export.xtf', pattern=r'^[A-Za-z0-9._-]+\.xtf$')


class JobOut(BaseModel):
    id: str
    kind: str
    status: str
    params: dict[str, Any]
    log: str
    error: str | None
    output_path: str | None
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None


class UploadOut(BaseModel):
    id: str
    original_name: str
    size_bytes: int
    created_at: datetime


# ------------------------------------------------ semantic transformation


class FileRef(BaseModel):
    """A file a job works on: one the caller uploaded, a shipped course file, or
    the transfer file an earlier ogr_to_interlis job of the caller wrote."""

    upload_id: str | None = None
    material_key: str | None = Field(default=None, max_length=300)
    job_id: str | None = Field(default=None, max_length=64)

    @model_validator(mode='after')
    def _exactly_one(self) -> 'FileRef':
        if sum(bool(v) for v in (self.upload_id, self.material_key, self.job_id)) != 1:
            raise ValueError('give exactly one of upload_id, material_key, job_id')
        return self


class UmltSetupRequest(BaseModel):
    """Compile the two models and load the source data (the mdWFS data source)."""

    source_model: FileRef
    target_model: FileRef
    source_data: FileRef
    # The coordinate reference system the models mean. INTERLIS coordinate
    # domains carry numbers, not an EPSG code, so it has to be said.
    srs_code: int = Field(default=2056, ge=1024, le=999999)


class OgrToInterlisRequest(BaseModel):
    """Element D, reading: an original dataset as a transfer file of a model."""

    source_model: FileRef
    original_data: FileRef
    srs_code: int = Field(default=2056, ge=1024, le=999999)
    # "layer -> Class" and "layer.field -> attribute", one per line. Parsed by
    # the worker against the actual layers; never reaches a command line.
    rules: str = Field(default='', max_length=20_000)


class InterlisToOgrRequest(BaseModel):
    """Element D, writing: the result of a transformation in an OGR format."""

    result_job_id: str = Field(max_length=64)
    output_format: str = Field(max_length=40)


class UmltCheckRequest(BaseModel):
    """Check a mapping against the models of a set-up.

    The mapping comes in one of its three representations: the UMLT text, the
    state of the diagram editor, or XMI. The answer carries all three back, so
    whichever the user edited, the other two follow.
    """

    setup_job_id: str
    umlt: str | None = Field(default=None, max_length=200_000)
    mapping: dict[str, Any] | None = None
    xmi: str | None = Field(default=None, max_length=2_000_000)
    # Name of the result, used for the DoTransform request that is prepared.
    name: str | None = Field(default=None, max_length=80)

    @model_validator(mode='after')
    def _one_representation(self) -> 'UmltCheckRequest':
        if sum(x is not None for x in (self.umlt, self.mapping, self.xmi)) != 1:
            raise ValueError('give exactly one of umlt, mapping, xmi')
        return self


# ---------------------------------------------------------- validation


class ValidationRequest(BaseModel):
    """Validate an uploaded transfer file or one of the shipped course datasets."""

    upload_id: str | None = None
    material_key: str | None = None
    # Optional override. ilivalidator reads the model from the file header on its
    # own; naming one here is only useful when the header itself is the problem.
    models: str | None = Field(default=None, max_length=200, pattern=_MODEL_RE)


class ValidationSummary(BaseModel):
    job_id: str
    status: str
    file_name: str
    # None while the job is still queued or running.
    ok: bool | None = None
    error_count: int = 0
    warning_count: int = 0
    info_count: int = 0
    tool_version: str = ''
    model_names: list[str] = Field(default_factory=list)
    created_at: datetime
    finished_at: datetime | None = None


class ValidationFinding(BaseModel):
    seq: int
    message: str
    object_tid: str | None = None
    class_name: str | None = None
    source_file: str | None = None
    line_no: int | None = None


class ValidationGroup(BaseModel):
    """One kind of problem, however often it occurs."""

    severity: str
    group_key: str
    sample_message: str
    hint_title: str | None = None
    hint_md: str | None = None
    count: int
    # Capped server-side: the rest of the group is the same problem again.
    findings: list[ValidationFinding]


class ValidationReport(BaseModel):
    summary: ValidationSummary
    groups: list[ValidationGroup]


class ValidationOverviewRow(BaseModel):
    """One participant's most recent validation, for the instructor view."""

    job_id: str
    email: str
    display_name: str
    db_role: str | None = None
    course_code: str | None = None
    status: str
    ok: bool | None = None
    error_count: int = 0
    warning_count: int = 0
    file_name: str
    created_at: datetime


class ValidationHintIn(BaseModel):
    match_pattern: str = Field(min_length=2, max_length=500)
    title: str = Field(default='', max_length=200)
    hint_md: str = Field(min_length=1, max_length=5000)
    sort: int = Field(default=100, ge=0, le=10000)


class ValidationHintOut(BaseModel):
    id: int
    match_pattern: str
    title: str
    hint_md: str
    sort: int
    is_active: bool


# ----------------------------------------------------------------- data


class LayerOut(BaseModel):
    schema_name: str
    table_name: str
    geometry_column: str | None
    geometry_type: str | None
    srid: int | None
    row_count_estimate: int


class QueryRequest(BaseModel):
    sql: str = Field(max_length=20000)
    max_rows: int = Field(default=500, ge=1, le=5000)


# --------------------------------------------------------------- sparql


class SparqlWikidataRequest(BaseModel):
    """A SPARQL query for the public Wikidata endpoint (proxied server-side)."""

    query: str = Field(min_length=1, max_length=10000)


class SparqlQueryRequest(BaseModel):
    """A SPARQL query for the platform's knowledge graph (Ontop or the triple store)."""

    query: str = Field(min_length=1, max_length=10000)


class SparqlLocalRequest(BaseModel):
    """A SPARQL query run over Turtle the student pasted, entirely in-process."""

    turtle: str = Field(min_length=1, max_length=200000)
    query: str = Field(min_length=1, max_length=10000)


# ------------------------------------------------------------------ ogc


class OgcFetchRequest(BaseModel):
    """A URL on one of the allowlisted OGC servers, fetched server-side.

    Only the URL travels: which host is acceptable is decided in
    ``services/ogc.py``, never by the caller.
    """

    url: str = Field(min_length=8, max_length=4000)


# --------------------------------------------------------------- legal


class ConsentRequest(BaseModel):
    # Only 'necessary' is pre-set; everything else defaults to false.
    categories: dict[str, bool]
    anon_id: str | None = Field(default=None, max_length=64)
