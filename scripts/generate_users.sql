\set ON_ERROR_STOP on

\if :{?course_group_role} \else \set course_group_role iat25 \endif
\if :{?user_prefix}       \else \set user_prefix       iat25_ \endif
\if :{?user_count}        \else \set user_count        30    \endif
\if :{?user_pad}          \else \set user_pad          2     \endif
\if :{?schema_suffixes}   \else \set schema_suffixes   kgs,isos,result \endif

\echo INFO: course_group_role = :course_group_role
\echo INFO: user_prefix       = :user_prefix
\echo INFO: user_count        = :user_count
\echo INFO: user_pad          = :user_pad
\echo INFO: schema_suffixes   = :schema_suffixes

-- Werte als Custom-GUCs setzen (nur fuer diese Session/Transaktion)
BEGIN;
SET LOCAL myvars.course_group_role = :'course_group_role';
SET LOCAL myvars.user_prefix       = :'user_prefix';
SET LOCAL myvars.user_count        = :'user_count';
SET LOCAL myvars.user_pad          = :'user_pad';
SET LOCAL myvars.schema_suffixes   = :'schema_suffixes';

-- Temp-Tabelle für CSV-Export erstellen
DROP TABLE IF EXISTS public.temp_user_credentials_export;
CREATE TABLE public.temp_user_credentials_export (
  username text,
  password text
);

DO $$
DECLARE
  grp_role       text := current_setting('myvars.course_group_role');
  user_prefix_v  text := current_setting('myvars.user_prefix');
  user_count_v   int  := current_setting('myvars.user_count')::int;
  user_pad_v     int  := current_setting('myvars.user_pad')::int;
  suffixes       text[] := string_to_array(current_setting('myvars.schema_suffixes'), ',');
  mask           text := 'FM' || repeat('0', user_pad_v);
  chars          text := 'abcdefghijklmnopqrstuvwxyz0123456789';
  i              int;
  uname          text;
  pwd            text;
  sfx            text;
  sname          text;
  schema_exists  boolean;
BEGIN
  IF user_pad_v < 1 OR user_pad_v > 4 THEN
    RAISE EXCEPTION 'user_pad must be between 1 and 4 (got %)', user_pad_v;
  END IF;
  IF array_length(suffixes,1) IS NULL THEN
    RAISE EXCEPTION 'schema_suffixes empty';
  END IF;

  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = grp_role) THEN
    EXECUTE format('CREATE ROLE %I WITH NOSUPERUSER NOINHERIT NOCREATEDB NOCREATEROLE NOREPLICATION', grp_role);
    RAISE NOTICE 'Created group role %', grp_role;
  ELSE
    RAISE NOTICE 'Group role % already exists', grp_role;
  END IF;

  FOR i IN 1..user_count_v LOOP
    uname := user_prefix_v || to_char(i, mask);
    pwd   := substr(md5(random()::text), 1, 12);

    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = uname) THEN
      EXECUTE format('CREATE ROLE %I WITH LOGIN PASSWORD %L IN ROLE %I', uname, pwd, grp_role);
      RAISE NOTICE 'Created user % with password %', uname, pwd;
      -- In temp table speichern für CSV-Export
      INSERT INTO public.temp_user_credentials_export (username, password) VALUES (uname, pwd);
    ELSE
      RAISE NOTICE 'User % already exists (skipped)', uname;
    END IF;

    -- Baue search_path aus allen Schemas dieses Users
    DECLARE
      user_search_path text := '';
    BEGIN
      FOREACH sfx IN ARRAY suffixes LOOP
        sfx := trim(sfx);
        sname := sfx || '_' || to_char(i, mask);
        IF user_search_path = '' THEN
          user_search_path := sname;
        ELSE
          user_search_path := user_search_path || ',' || sname;
        END IF;
      END LOOP;

      -- Setze search_path für diesen User (seine Schemas, dann public als Fallback)
      EXECUTE format('ALTER ROLE %I SET search_path TO %s,public', uname, user_search_path);
      RAISE NOTICE 'Set search_path for % to: %,public', uname, user_search_path;
    END;

    FOREACH sfx IN ARRAY suffixes LOOP
      sfx := trim(sfx);
      sname := sfx || '_' || to_char(i, mask);

      SELECT EXISTS (
        SELECT 1 FROM information_schema.schemata WHERE schema_name = sname
      ) INTO schema_exists;

      IF NOT schema_exists THEN
        EXECUTE format('CREATE SCHEMA %I AUTHORIZATION %I', sname, uname);
        RAISE NOTICE 'Created schema % for user %', sname, uname;
      ELSE
        RAISE NOTICE 'Schema % already exists (skipped)', sname;
      END IF;

      EXECUTE format('GRANT ALL ON SCHEMA %I TO %I', sname, uname);
    END LOOP;
  END LOOP;

  RAISE NOTICE 'Finished creating % users and schemas', user_count_v;
END
$$;

COMMIT;

-- Hinweis: CSV-Export erfolgt im BAT-Skript nach erfolgreichem COMMIT

