import logging
from functools import lru_cache
from typing import Any, Literal
from urllib.parse import urlsplit

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

log = logging.getLogger('interop.config')

DEV_ENVIRONMENTS = {'dev', 'development', 'local', 'test'}
LOOPBACK = {'localhost', '127.0.0.1', '::1'}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')

    # --- databases ----------------------------------------------------
    # Application state. Seat roles cannot connect here.
    app_db_dsn: str = Field(alias='APP_DB_DSN')
    # Teaching database, as the API role (CREATEROLE) — used for provisioning.
    course_db_dsn: str = Field(alias='COURSE_DB_DSN')

    # What participants type into QGIS. Only used to render connection strings.
    course_db_public_host: str = Field(default='localhost', alias='COURSE_DB_PUBLIC_HOST')
    course_db_public_port: int = Field(default=5432, alias='COURSE_DB_PUBLIC_PORT')
    course_db_name: str = Field(default='interop_course', alias='COURSE_DB_NAME')
    # Reached from inside the Docker network by the worker's ili2pg/ogr2ogr calls.
    course_db_internal_host: str = Field(default='db', alias='COURSE_DB_INTERNAL_HOST')
    course_db_internal_port: int = Field(default=5432, alias='COURSE_DB_INTERNAL_PORT')

    # --- security -----------------------------------------------------
    environment: str = Field(default='production', alias='ENVIRONMENT')
    # 'local': one person on their own computer. No sign-in, no courses, no seats; one
    # workspace is set up by itself (services/workspace.py). 'course': accounts, courses
    # and seats. An installation that does not say which it is, is a course: leaving the
    # sign-in away has to be somebody's decision (deploy/init_env.py makes it).
    platform_mode: Literal['local', 'course'] = Field(default='course', alias='PLATFORM_MODE')
    # The address the web interface is published on (docker-compose.local.yml).
    web_bind: str = Field(default='127.0.0.1', alias='WEB_BIND')
    # Signs session JWTs. Rotating it logs everybody out.
    jwt_secret: str = Field(alias='JWT_SECRET')
    jwt_ttl_hours: int = Field(default=12, alias='JWT_TTL_HOURS')
    # urlsafe-base64 32-byte Fernet key; decrypts seat.db_password_enc.
    # Losing it means every seat password must be reset.
    encryption_key: str = Field(alias='APP_ENCRYPTION_KEY')
    # Salt for consent.ip_hash. Not a secret in the cryptographic sense, but it must
    # not be derivable, or the hashes become reversible by brute force over IPv4.
    ip_hash_salt: str = Field(default='', alias='IP_HASH_SALT')

    allowed_origins: str = Field(default='http://localhost:5173', alias='ALLOWED_ORIGINS')
    public_base_url: str = Field(default='http://localhost:8080', alias='PUBLIC_BASE_URL')

    # Created at first startup if no admin exists at all.
    bootstrap_admin_email: str | None = Field(default=None, alias='BOOTSTRAP_ADMIN_EMAIL')
    bootstrap_admin_password: str | None = Field(default=None, alias='BOOTSTRAP_ADMIN_PASSWORD')

    # --- files & jobs -------------------------------------------------
    data_dir: str = Field(default='/data', alias='DATA_DIR')
    # Read-only mount of shared_data/ (models, exercise data, mappings). The federal
    # inventories are downloaded into DATA_DIR/material (services/federal_data.py).
    course_material_dir: str = Field(default='/material', alias='COURSE_MATERIAL_DIR')
    max_upload_mb: int = Field(default=512, alias='MAX_UPLOAD_MB')
    file_retention_days: int = Field(default=30, alias='FILE_RETENTION_DAYS')
    job_timeout_seconds: int = Field(default=1800, alias='JOB_TIMEOUT_SECONDS')
    worker_poll_seconds: float = Field(default=2.0, alias='WORKER_POLL_SECONDS')

    ogr2ogr_bin: str = Field(default='ogr2ogr', alias='OGR2OGR_BIN')
    ogrinfo_bin: str = Field(default='ogrinfo', alias='OGRINFO_BIN')
    java_bin: str = Field(default='java', alias='JAVA_BIN')
    ili2pg_jar: str = Field(default='/opt/ili2pg/ili2pg.jar', alias='ILI2PG_JAR')
    ilivalidator_jar: str = Field(
        default='/opt/ilivalidator/ilivalidator.jar', alias='ILIVALIDATOR_JAR'
    )
    # ili2c compiles a model to IMD16; ili2py renders that to a mermaid diagram.
    ili2c_jar: str = Field(default='/opt/ili2c/ili2c.jar', alias='ILI2C_JAR')
    ili2py_bin: str = Field(default='/opt/ili2py/ili2py', alias='ILI2PY_BIN')
    # ili2gpkg is the one-to-one processor of the semantic transformation: ili2db
    # with a GeoPackage file behind it, so a transformation needs no database seat.
    ili2gpkg_jar: str = Field(default='/opt/ili2gpkg/ili2gpkg.jar', alias='ILI2GPKG_JAR')
    ili2gpkg_heap_mb: int = Field(default=768, alias='ILI2GPKG_HEAP_MB')
    # The engine holds a dataset in memory; teaching data finish in seconds.
    transform_timeout_seconds: int = Field(default=600, alias='TRANSFORM_TIMEOUT_SECONDS')
    # Set-ups and transformations together, per user. Trying a mapping, reading
    # the report and trying again is the whole point, so this is generous.
    transform_max_per_hour: int = Field(default=60, alias='TRANSFORM_MAX_PER_HOUR')
    # Capped so one large transfer file cannot push the worker container over its
    # memory limit and take the queue down with it.
    ilivalidator_heap_mb: int = Field(default=1024, alias='ILIVALIDATOR_HEAP_MB')
    # Validation is the one job a participant repeats while fixing a file, so it
    # gets its own, tighter budget instead of the general job timeout.
    validation_timeout_seconds: int = Field(default=300, alias='VALIDATION_TIMEOUT_SECONDS')
    # Per-user throttle. Iterating is the point, so this is generous — it exists
    # to stop a loop, not to ration the exercise.
    validation_max_per_hour: int = Field(default=20, alias='VALIDATION_MAX_PER_HOUR')

    # --- course calendar ----------------------------------------------
    # Course dates are Swiss calendar days, while the containers and the database
    # run on UTC. Seat expiry and the database port gate both count days here.
    course_timezone: str = Field(default='Europe/Zurich', alias='COURSE_TIMEZONE')

    # --- OGC web services ---------------------------------------------
    # Extra hosts the OGC document proxy may fetch from, comma-separated and
    # matched exactly (https, port 443). They are added to the built-in list in
    # services/ogc.py — for a service a semester happens to need, without a
    # release. Everything else stays refused.
    ogc_extra_hosts: str = Field(default='', alias='OGC_EXTRA_HOSTS')

    # --- knowledge graph (ARCHITECTURE.md §5.5) ------------------------
    # The two private SPARQL endpoints the linked-data page proxies: Ontop (the
    # virtual graph over PostGIS) and Fuseki (the materialised copy). Fixed service
    # names on the compose network; there is no setting that points them elsewhere
    # by accident in production.
    kg_sparql_url: str = Field(default='http://kg:8080/sparql', alias='KG_SPARQL_URL')
    triplestore_sparql_url: str = Field(
        default='http://triplestore:3030/ds/sparql', alias='TRIPLESTORE_SPARQL_URL'
    )

    # --- MCP service «geo-kurs» (ARCHITECTURE.md §5.6) -----------------
    # Shared with the MCP container only: it presents this key when it asks the API
    # whether a participant's token is good (/api/v1/mcp/introspect). Empty means
    # the MCP service is not set up — the token page says so and nobody passes.
    mcp_service_key: str = Field(default='', alias='MCP_SERVICE_KEY')

    @property
    def mcp_public_url(self) -> str:
        return self.public_base_url.rstrip('/') + '/mcp'

    # --- legal --------------------------------------------------------
    # Bump when the privacy policy changes: the banner reappears for everyone whose
    # stored consent is for an older version.
    privacy_policy_version: str = Field(default='2026-12-28', alias='PRIVACY_POLICY_VERSION')
    # Bump when the terms of use change in substance (frontend: terms-page.tsx). Every
    # account whose stored acceptance is for another version is asked again before it
    # sees the application, and cannot claim a seat until it has accepted.
    terms_version: str = Field(default='2026-12-28', alias='TERMS_VERSION')

    # --- operator: who runs this instance -------------------------------
    # The imprint, the privacy policy and the terms of use speak for whoever runs
    # an instance — never for the authors of the software. So nothing is assumed:
    # without these settings the three pages say that the operator has provided no
    # details, no terms are put to anyone, and outgoing requests carry no contact
    # address. Name, place and e-mail are the minimum; outside development the API
    # refuses to start without them (validate_security).
    operator_name: str = Field(default='', alias='OPERATOR_NAME')
    # Legal form, in German and (optionally) English: 'Einzelunternehmen', 'AG', …
    operator_legal_form: str = Field(default='', alias='OPERATOR_LEGAL_FORM')
    operator_legal_form_en: str = Field(default='', alias='OPERATOR_LEGAL_FORM_EN')
    # The natural person behind it, where the form calls for one.
    operator_owner: str = Field(default='', alias='OPERATOR_OWNER')
    operator_register_no: str = Field(default='', alias='OPERATOR_REGISTER_NO')
    # Seat, in German and (optionally) English: 'Zürich, Schweiz'.
    operator_place: str = Field(default='', alias='OPERATOR_PLACE')
    operator_place_en: str = Field(default='', alias='OPERATOR_PLACE_EN')
    operator_email: str = Field(default='', alias='OPERATOR_EMAIL')

    @property
    def operator_configured(self) -> bool:
        return all(v.strip() for v in (self.operator_name, self.operator_place, self.operator_email))

    @property
    def operator(self) -> dict[str, Any] | None:
        """What the legal pages show, or None while nobody has said who runs this."""
        if not self.operator_configured:
            return None
        form, place = self.operator_legal_form.strip(), self.operator_place.strip()
        return {
            'name': self.operator_name.strip(),
            'legal_form_de': form,
            'legal_form_en': self.operator_legal_form_en.strip() or form,
            'owner': self.operator_owner.strip(),
            'register_no': self.operator_register_no.strip(),
            'place_de': place,
            'place_en': self.operator_place_en.strip() or place,
            'email': self.operator_email.strip(),
        }

    @property
    def outbound_user_agent(self) -> str:
        """How this instance introduces itself to the public services it calls.

        Wikidata and the OGC servers ask for a descriptive User-Agent with a contact.
        The contact is the operator's; a copy without one says so instead of
        borrowing somebody else's address.
        """
        if not self.operator_configured:
            return ('interop-platform course platform '
                    '(GIS interoperability teaching; operator not configured)')
        host = urlsplit(self.public_base_url).hostname or 'localhost'
        return (f'{host} course platform '
                f'(GIS interoperability teaching; contact {self.operator_email.strip()})')

    @property
    def is_local(self) -> bool:
        return self.platform_mode == 'local'

    @property
    def session_hours(self) -> int:
        """Nobody signs in locally, so a session there must not run out over lunch."""
        return 24 * 365 if self.is_local else self.jwt_ttl_hours

    @property
    def is_dev(self) -> bool:
        return self.environment.strip().lower() in DEV_ENVIRONMENTS

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(',') if o.strip()]

    def validate_security(self) -> None:
        """Refuse to start in a configuration that would be unsafe on a server."""
        weak = {'change-me', 'changeme', 'secret', ''}
        if self.jwt_secret.strip().lower() in weak or len(self.jwt_secret) < 32:
            raise RuntimeError(
                'JWT_SECRET is missing, too short (<32 chars) or a placeholder. '
                'Generate one with: python -c "import secrets;print(secrets.token_urlsafe(48))"'
            )
        if self.is_local:
            host = urlsplit(self.public_base_url).hostname
            if not self.is_dev or self.web_bind not in LOOPBACK or host not in LOOPBACK:
                raise RuntimeError(
                    'PLATFORM_MODE=local has no sign-in: whoever reaches it, owns it. It runs only '
                    'on your own computer — with ENVIRONMENT=dev, WEB_BIND=127.0.0.1 and a '
                    'PUBLIC_BASE_URL on localhost. For other people or a server, set '
                    'PLATFORM_MODE=course.'
                )
        if not self.ip_hash_salt and not self.is_dev:
            raise RuntimeError(
                'IP_HASH_SALT must be set outside development — without it the consent '
                'log stores hashes that can be reversed by enumerating the IPv4 space.'
            )
        if self.mcp_service_key and len(self.mcp_service_key) < 32:
            raise RuntimeError(
                'MCP_SERVICE_KEY is shorter than 32 characters. Generate one with: '
                'openssl rand -base64 36 | tr -d "/+="'
            )
        if not self.operator_configured:
            if not self.is_dev:
                raise RuntimeError(
                    'OPERATOR_NAME, OPERATOR_PLACE and OPERATOR_EMAIL must be set outside '
                    'development: an instance other people use needs an imprint, a privacy '
                    'policy and terms of use that name whoever runs it. See deploy/.env.example.'
                )
            log.warning(
                'No operator configured (OPERATOR_NAME, OPERATOR_PLACE, OPERATOR_EMAIL): the '
                'legal pages show a notice instead of an imprint, and no terms of use apply.'
            )
        if self.is_dev:
            log.warning('ENVIRONMENT=%s — development mode.', self.environment)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
