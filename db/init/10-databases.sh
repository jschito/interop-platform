#!/bin/bash
# =====================================================================
#  Runs once, on an empty data directory, inside postgis/postgis:16-3.4.
#  Creates the two databases and the application role.
#
#  POSTGRES_DB / POSTGRES_USER / POSTGRES_PASSWORD are the superuser and its
#  bootstrap database; they must never be handed to a participant.
# =====================================================================
set -euo pipefail

: "${APP_DB_NAME:=interop_app}"
: "${APP_DB_USER:=interop_api}"
: "${COURSE_DB_NAME:=interop_course}"

if [ -z "${APP_DB_PASSWORD:-}" ]; then
  echo "FATAL: APP_DB_PASSWORD is not set — refusing to create a passwordless API role." >&2
  exit 1
fi

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
    CREATE ROLE ${APP_DB_USER} WITH LOGIN PASSWORD '${APP_DB_PASSWORD}'
        NOSUPERUSER NOCREATEDB CREATEROLE NOREPLICATION;

    -- PostgreSQL 16 grants a CREATEROLE role ADMIN OPTION on the roles it creates,
    -- but neither SET nor INHERIT (createrole_self_grant defaults to empty). Without
    -- SET, "CREATE SCHEMA <s> AUTHORIZATION <seat>" fails with
    -- "must be able to SET ROLE ...". Grant SET so provisioning can hand each schema
    -- to its seat; INHERIT is deliberately NOT granted, so the API role does not
    -- silently acquire every participant's privileges on its own connections.
    ALTER ROLE ${APP_DB_USER} SET createrole_self_grant = 'set';

    CREATE DATABASE ${APP_DB_NAME} OWNER ${APP_DB_USER};
    -- Owned by the API role, not the superuser: provisioning has to GRANT CONNECT on
    -- this database to each course group role, and PostgreSQL treats a GRANT issued
    -- without ownership or GRANT OPTION as a *warning*, not an error. As a non-owner
    -- the API role would appear to succeed while granting nothing, and every seat
    -- would fail at login with "User does not have CONNECT privilege".
    CREATE DATABASE ${COURSE_DB_NAME} OWNER ${APP_DB_USER};
EOSQL

# --- application database: reachable by the API role only -------------
# Seat roles have LOGIN and reach the same server over the published port, so
# PUBLIC's implicit CONNECT on every database must be revoked here.
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$APP_DB_NAME" <<-EOSQL
    REVOKE ALL ON DATABASE ${APP_DB_NAME} FROM PUBLIC;
    GRANT CONNECT ON DATABASE ${APP_DB_NAME} TO ${APP_DB_USER};
    REVOKE ALL ON SCHEMA public FROM PUBLIC;
    GRANT ALL ON SCHEMA public TO ${APP_DB_USER};
EOSQL

# --- course database: PostGIS + the extensions ili2pg needs -----------
# Replaces scripts/setup_database.sql, which had to be run by hand as admin.
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$COURSE_DB_NAME" <<-EOSQL
    CREATE EXTENSION IF NOT EXISTS postgis;
    CREATE EXTENSION IF NOT EXISTS postgis_topology;
    CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

    -- No implicit access: CONNECT is granted per course group role during
    -- provisioning, and disappears when the course is deleted.
    REVOKE ALL ON DATABASE ${COURSE_DB_NAME} FROM PUBLIC;

    -- Same reasoning as the database owner above: provisioning grants rights on the
    -- public schema to each course group, which only works if it owns that schema.
    ALTER SCHEMA public OWNER TO ${APP_DB_USER};

    -- ili2pg writes its bookkeeping tables (t_ili2db_*) into public when no target
    -- schema is given. Participants need DML there but must not create objects.
    REVOKE CREATE ON SCHEMA public FROM PUBLIC;
    GRANT USAGE ON SCHEMA public TO PUBLIC;
EOSQL

echo "[init] created ${APP_DB_NAME} and ${COURSE_DB_NAME}"
