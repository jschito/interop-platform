-- =====================================================================
-- Setup PostGIS Extensions und ili2pg Berechtigungen (einmalig als Admin)
-- Muss VOR dem ersten Import ausgeführt werden
-- =====================================================================

-- PostGIS Extension (benötigt für räumliche Daten)
CREATE EXTENSION IF NOT EXISTS postgis;

-- UUID Extension (benötigt von ili2pg)
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Optional: weitere Extensions
CREATE EXTENSION IF NOT EXISTS postgis_topology;

\echo INFO: Extensions erstellt

-- Berechtigungen auf public schema für alle Kurs-Gruppen
-- (Falls mehrere Kurse gleichzeitig laufen)

\if :{?course_group_role} \else \set course_group_role iat25 \endif

\echo INFO: Setze Berechtigungen für Gruppe :course_group_role

-- Setze Variable für DO-Block
SET LOCAL myvars.course_group_role = :'course_group_role';

-- USAGE auf public schema
GRANT USAGE ON SCHEMA public TO :course_group_role;

-- Berechtigungen auf t_ili2db_* Tabellen (falls sie im public schema liegen)
DO $$
DECLARE
  r RECORD;
  grp_role text := current_setting('myvars.course_group_role');
BEGIN
  FOR r IN
    SELECT tablename
    FROM pg_tables
    WHERE schemaname = 'public'
    AND tablename LIKE 't_ili2db%'
  LOOP
    EXECUTE format('GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.%I TO %I',
                   r.tablename,
                   grp_role);
    RAISE NOTICE 'Granted permissions on public.% to %', r.tablename, grp_role;
  END LOOP;
END $$;

-- Berechtigungen auf t_ili2db_* Tabellen (falls sie im public schema liegen)
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO :course_group_role;

-- Default Privileges für zukünftige Tabellen
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO :course_group_role;

-- Sequenzen
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO :course_group_role;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT USAGE, SELECT ON SEQUENCES TO :course_group_role;

\echo INFO: Setup abgeschlossen für :course_group_role

