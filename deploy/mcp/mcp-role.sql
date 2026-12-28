-- The database role of the MCP service «geo-kurs» (docs/ARCHITECTURE.md §5.6).
--
-- mcp_reader reads the course reference data and nothing else: the schemas kg_kgs and
-- kg_isos (the inventories as ili2pg imports them, LV95) and kg (the knowledge-graph
-- tables, WGS 84). No participant schema, no access to interop_app at all. Read-only by
-- default, 15 s per statement — the limits of the tool postgis_lesen are the role's.
--
-- Run by deploy/mcp/setup-role.sh as the superuser; idempotent. load-reference.sh calls
-- it again after rebuilding the three schemas, because DROP SCHEMA takes the grants along.
-- Expects the psql variables mcp_password and course_db.

\set ON_ERROR_STOP on
BEGIN;

DO $$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'mcp_reader') THEN
    CREATE ROLE mcp_reader;
  END IF;
END $$;
ALTER ROLE mcp_reader WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOREPLICATION
  CONNECTION LIMIT 8 PASSWORD :'mcp_password';
ALTER ROLE mcp_reader SET statement_timeout = '15s';
ALTER ROLE mcp_reader SET default_transaction_read_only = on;
ALTER ROLE mcp_reader SET idle_in_transaction_session_timeout = '30s';
ALTER ROLE mcp_reader SET search_path = kg, kg_kgs, kg_isos, public;
GRANT CONNECT ON DATABASE :"course_db" TO mcp_reader;

DO $$
DECLARE s text;
BEGIN
  FOREACH s IN ARRAY ARRAY['kg', 'kg_kgs', 'kg_isos'] LOOP
    IF EXISTS (SELECT FROM pg_namespace WHERE nspname = s) THEN
      EXECUTE format('GRANT USAGE ON SCHEMA %I TO mcp_reader', s);
      EXECUTE format('GRANT SELECT ON ALL TABLES IN SCHEMA %I TO mcp_reader', s);
    ELSE
      RAISE NOTICE 'schema % missing - run deploy/kg/load-reference.sh first', s;
    END IF;
  END LOOP;
END $$;

COMMIT;
