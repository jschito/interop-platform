-- =====================================================================
-- Grant permissions for ili2pg
-- Gibt Usern die nötigen Rechte für ili2pg-Operationen
-- =====================================================================

-- Für alle User des Kurses:
-- 1. USAGE auf public schema (für ili2db Metadaten-Tabellen)
-- 2. SELECT/INSERT/UPDATE auf t_ili2db_* Tabellen

\if :{?course_group_role} \else \set course_group_role iat25 \endif

\echo INFO: Setze Berechtigungen für Gruppe :course_group_role

-- USAGE auf public schema (damit User auf t_ili2db_* Tabellen zugreifen können)
GRANT USAGE ON SCHEMA public TO :course_group_role;

-- Berechtigungen auf ALLE bestehenden Tabellen in public
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO :course_group_role;

-- Explizite Berechtigungen auf t_ili2db_* Tabellen (falls sie existieren)
-- Setze Variable für DO-Block
SET LOCAL myvars.course_group_role = :'course_group_role';

DO $$
DECLARE
  tbl record;
  grp_role text := current_setting('myvars.course_group_role');
BEGIN
  FOR tbl IN
    SELECT tablename
    FROM pg_tables
    WHERE schemaname = 'public'
    AND tablename LIKE 't_ili2db_%'
  LOOP
    EXECUTE format('GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.%I TO %I',
                   tbl.tablename,
                   grp_role);
    RAISE NOTICE 'Granted permissions on public.%', tbl.tablename;
  END LOOP;
END $$;

-- Automatische Berechtigungen für zukünftige Tabellen
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO :course_group_role;

-- Sequenzen (für t_ili2db_seq)
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO :course_group_role;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT USAGE, SELECT ON SEQUENCES TO :course_group_role;

\echo INFO: Berechtigungen gesetzt für :course_group_role

