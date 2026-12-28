-- =====================================================================
--  interop_app — application schema
--  Applied by backend/app/db.py at startup (idempotent, tracked in schema_migration).
--  NEVER holds course data; seat roles cannot connect to this database.
-- =====================================================================

CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS citext;

CREATE TABLE IF NOT EXISTS schema_migration (
    version     text PRIMARY KEY,
    applied_at  timestamptz NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------- users

CREATE TABLE IF NOT EXISTS app_user (
    id             uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    email          citext NOT NULL UNIQUE,
    password_hash  text   NOT NULL,
    display_name   text   NOT NULL DEFAULT '',
    role           text   NOT NULL DEFAULT 'student'
                          CHECK (role IN ('admin', 'instructor', 'student')),
    is_active      boolean NOT NULL DEFAULT true,
    created_at     timestamptz NOT NULL DEFAULT now(),
    last_login_at  timestamptz
);

-- --------------------------------------------------------------- course

CREATE TABLE IF NOT EXISTS course (
    id                   uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    -- Also the PostgreSQL group role name, so it must be a safe identifier.
    code                 text NOT NULL UNIQUE
                              CHECK (code ~ '^[a-z][a-z0-9_]{1,30}$'),
    title                text NOT NULL,
    description          text NOT NULL DEFAULT '',
    seat_count           int  NOT NULL CHECK (seat_count BETWEEN 1 AND 200),
    seat_pad             int  NOT NULL DEFAULT 2 CHECK (seat_pad BETWEEN 1 AND 4),
    -- e.g. {kgs,isos,result} — one schema per suffix per seat
    schema_suffixes      text[] NOT NULL DEFAULT ARRAY['kgs', 'isos', 'result'],
    starts_on            date NOT NULL,
    ends_on              date NOT NULL,
    -- Roles stay valid this long after ends_on, then expire on their own.
    grace_days           int  NOT NULL DEFAULT 14 CHECK (grace_days BETWEEN 0 AND 365),
    -- Argon2 hash of the enrollment key; NULL = seats cannot be self-claimed.
    enrollment_key_hash  text,
    is_open              boolean NOT NULL DEFAULT true,
    created_by           uuid REFERENCES app_user (id) ON DELETE SET NULL,
    created_at           timestamptz NOT NULL DEFAULT now(),
    CHECK (ends_on >= starts_on)
);

-- ----------------------------------------------------------------- seat

CREATE TABLE IF NOT EXISTS seat (
    id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    course_id     uuid NOT NULL REFERENCES course (id) ON DELETE CASCADE,
    seat_no       int  NOT NULL CHECK (seat_no > 0),
    -- PostgreSQL login role, e.g. iat26_07
    db_role       text NOT NULL UNIQUE,
    -- Fernet ciphertext, key = APP_ENCRYPTION_KEY. The participant must be able to
    -- read this password back, so it cannot be a one-way hash — but it must not sit
    -- in the database in clear either (the legacy setup used a plaintext CSV).
    db_password_enc text NOT NULL,
    claimed_by    uuid REFERENCES app_user (id) ON DELETE SET NULL,
    claimed_at    timestamptz,
    UNIQUE (course_id, seat_no)
);

CREATE INDEX IF NOT EXISTS seat_claimed_by_idx ON seat (claimed_by);

-- --------------------------------------------------------------- upload

CREATE TABLE IF NOT EXISTS upload (
    id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id       uuid NOT NULL REFERENCES app_user (id) ON DELETE CASCADE,
    original_name text NOT NULL,
    stored_path   text NOT NULL,
    size_bytes    bigint NOT NULL,
    content_type  text NOT NULL DEFAULT '',
    created_at    timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS upload_user_idx ON upload (user_id, created_at DESC);

-- ------------------------------------------------------------------ job

CREATE TABLE IF NOT EXISTS job (
    id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id      uuid NOT NULL REFERENCES app_user (id) ON DELETE CASCADE,
    seat_id      uuid REFERENCES seat (id) ON DELETE SET NULL,
    kind         text NOT NULL CHECK (kind IN (
                     'ogr2ogr',
                     'ili2pg_schemaimport',
                     'ili2pg_import',
                     'ili2pg_export')),
    status       text NOT NULL DEFAULT 'queued' CHECK (status IN (
                     'queued', 'running', 'succeeded', 'failed', 'cancelled')),
    params       jsonb NOT NULL DEFAULT '{}'::jsonb,
    output_path  text,
    log          text NOT NULL DEFAULT '',
    error        text,
    attempts     int  NOT NULL DEFAULT 0,
    created_at   timestamptz NOT NULL DEFAULT now(),
    started_at   timestamptz,
    finished_at  timestamptz
);

-- The worker's claim query: queued jobs, oldest first.
CREATE INDEX IF NOT EXISTS job_queue_idx ON job (created_at) WHERE status = 'queued';
CREATE INDEX IF NOT EXISTS job_user_idx  ON job (user_id, created_at DESC);

-- -------------------------------------------------------------- consent

-- DSGVO Art. 7(1): the controller must be able to demonstrate consent.
CREATE TABLE IF NOT EXISTS consent (
    id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         uuid REFERENCES app_user (id) ON DELETE SET NULL,
    -- Random client-side id for visitors who are not logged in.
    anon_id         text,
    categories      jsonb NOT NULL,
    policy_version  text  NOT NULL,
    -- Salted hash, never the address itself.
    ip_hash         text,
    user_agent      text NOT NULL DEFAULT '',
    created_at      timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS consent_user_idx ON consent (user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS consent_anon_idx ON consent (anon_id, created_at DESC);

-- ------------------------------------------------------------ audit_log

CREATE TABLE IF NOT EXISTS audit_log (
    id         bigserial PRIMARY KEY,
    actor_id   uuid REFERENCES app_user (id) ON DELETE SET NULL,
    action     text NOT NULL,
    target     text NOT NULL DEFAULT '',
    detail     jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS audit_log_created_idx ON audit_log (created_at DESC);
