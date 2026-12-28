-- =====================================================================
--  Semantic transformation (UMLT / mdWFS)
--
--  Two job kinds:
--    umlt_setup      compile the source and the target model, load the
--                    source data into a working store
--    umlt_transform  execute one UMLT mapping against a set-up (DoTransform)
--
--  Their state needs no tables of its own. A set-up and a result are a job
--  row plus the files in its output directory; both are found through the
--  job table, belong to the job's user, and disappear with the job when the
--  retention window closes — so there is nothing extra to export on a
--  data-subject request and nothing extra to delete.
--
--  The CHECK from 002 lists the kinds explicitly, so it is replaced.
--
--  'ili2py_diagram' is added here as well. The model-diagram page has been
--  enqueueing that kind since it was built, but no migration ever allowed
--  it: on a database where 002 has run, creating a diagram job violates the
--  constraint. This closes that gap for every installation, whatever was
--  done to an individual database by hand in the meantime.
-- =====================================================================

ALTER TABLE job DROP CONSTRAINT IF EXISTS job_kind_check;
ALTER TABLE job ADD CONSTRAINT job_kind_check CHECK (kind IN (
    'ogr2ogr',
    'ili2pg_schemaimport',
    'ili2pg_import',
    'ili2pg_export',
    'ilivalidator',
    'ili2py_diagram',
    'umlt_setup',
    'umlt_transform'));

-- The result list of a set-up and the hourly limit both look jobs up by
-- user and kind.
CREATE INDEX IF NOT EXISTS job_user_kind_created_idx
    ON job (user_id, kind, created_at DESC);
