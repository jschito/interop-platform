-- =====================================================================
--  Full MDDTWR: the two ends of the chain
--
--  Two job kinds around the semantic transformation of 005:
--    ogr_to_interlis   an original dataset in an OGR format + a model
--                      -> a validated XTF/ITF (element D, reading)
--    interlis_to_ogr   the target store of a transformation
--                      -> an OGR format again (element D, writing)
--
--  Like the 005 kinds they need no tables of their own: a job row plus the
--  files in its output directory, owned by the job's user and removed with
--  the job by the retention policy. The transfer file an ogr_to_interlis job
--  writes becomes the source data of a umlt_setup job of the same user.
--
--  The CHECK lists the kinds explicitly, so it is replaced once more.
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
    'umlt_transform',
    'ogr_to_interlis',
    'interlis_to_ogr'));
