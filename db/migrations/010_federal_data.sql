-- =====================================================================
--  Federal inventories, downloaded on request
--
--  One job kind: 'federal_data' fetches the KGS or the ISOS inventory from
--  the federal geodata service, checks it and installs it for everybody on
--  this instance (services/federal_data.py). It needs no table: what is
--  installed is described by a file next to the data.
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
    'interlis_to_ogr',
    'federal_data'));
