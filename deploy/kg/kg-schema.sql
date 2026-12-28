-- Schema kg: the tables the knowledge graph reads (deploy/kg/mapping.obda), and the
-- read-only role kg_reader that Ontop logs in with. Run by load-reference.sh as the
-- superuser, after the reference imports kg_kgs and kg_isos; rebuilt on every run.
--
-- Expects the psql variables kg_password and course_db.
--
-- Why tables and not views: the reference data changes only when the script runs,
-- and the GeoSPARQL filters Ontop generates (ST_Within, ST_DWithin …) need a GiST
-- index on exactly the geometry they compare. Geometries are WGS 84 (EPSG:4326):
-- a GeoSPARQL wktLiteral without a CRS IRI is CRS84 (lon lat), which is what
-- PostGIS writes for 4326 — and the order the platform's maps expect.

\set ON_ERROR_STOP on
BEGIN;

-- ------------------------------------------------------------------ the role
DO $$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'kg_reader') THEN
    CREATE ROLE kg_reader;
  END IF;
END $$;
ALTER ROLE kg_reader WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOREPLICATION
  CONNECTION LIMIT 10 PASSWORD :'kg_password';
ALTER ROLE kg_reader SET statement_timeout = '30s';
ALTER ROLE kg_reader SET default_transaction_read_only = on;
GRANT CONNECT ON DATABASE :"course_db" TO kg_reader;

-- ---------------------------------------------------------------- the schema
DROP SCHEMA IF EXISTS kg CASCADE;
CREATE SCHEMA kg;
COMMENT ON SCHEMA kg IS
  'Knowledge graph source tables, built from kg_kgs and kg_isos by deploy/kg/load-reference.sh. Do not edit.';

-- KGS objects --------------------------------------------------------------
CREATE TABLE kg.cultural_property AS
SELECT o.objekt_nr                                  AS inventory_number,
       o.beschreibung                               AS name,
       NULLIF(btrim(o.kurztext), '')                AS short_text,
       o.gemeinde                                   AS municipality,
       NULLIF(btrim(o.ehemaligegemeinde), '')       AS former_municipality,
       c.ilicode                                    AS canton_code,
       -- CHCantonCode lists the cantons in the order of the Federal Statistical
       -- Office, starting at 0; ld.admin.ch numbers them from 1. FL and CH get none.
       CASE WHEN c.itfcode BETWEEN 0 AND 25 THEN c.itfcode + 1 END AS canton_bfs,
       k.ilicode                                    AS category_code,
       ST_Transform(o.punktkoordinate, 4326)::geometry(Point, 4326) AS geom
FROM kg_kgs.kgs_objekt o
JOIN kg_kgs.kgs_objekt_kgs_kategorie k ON k.t_id = o.kgs_kategorie
LEFT JOIN kg_kgs.chcantoncode c        ON c.t_id = o.kanton;
ALTER TABLE kg.cultural_property ADD PRIMARY KEY (inventory_number);
CREATE INDEX ON kg.cultural_property USING gist (geom);

CREATE TABLE kg.kgs_object_type AS
SELECT objektcode           AS code,
       objektbezeichnung_de AS label_de,
       objektbezeichnung_fr AS label_fr,
       objektbezeichnung_it AS label_it
FROM kg_kgs.objektarten_catalogue;
ALTER TABLE kg.kgs_object_type ADD PRIMARY KEY (code);

CREATE TABLE kg.cultural_property_object_type AS
SELECT DISTINCT o.objekt_nr AS inventory_number, c.objektcode AS code
FROM kg_kgs.objektarten_catref r
JOIN kg_kgs.kgs_objekt o            ON o.t_id = r.kgs_objekt_objektart
JOIN kg_kgs.objektarten_catalogue c ON c.t_id = r.areference;
ALTER TABLE kg.cultural_property_object_type ADD PRIMARY KEY (inventory_number, code);

-- ISOS sites ---------------------------------------------------------------
-- smart2Inheritance puts the sites of the base topic (ISOSBase.Ortsbild) and of the
-- extended topic (ISOS.Ortsbild) into two tables; their ids do not overlap.
CREATE TEMP TABLE isos_site_src ON COMMIT DROP AS
SELECT t_id, false AS is_extended, id, aname, aname_de, aname_fr, aname_it, koordinaten,
       siedlungskategorie, url
FROM kg_isos.ortsbild
UNION ALL
SELECT t_id, true, id, aname, aname_de, aname_fr, aname_it, koordinaten,
       siedlungskategorie, url
FROM kg_isos.isos_v2isos_ortsbild;

CREATE TABLE kg.settlement_site AS
SELECT s.id                                    AS site_id,
       COALESCE(s.aname_de, s.aname)           AS name,
       s.aname_fr                              AS name_fr,
       s.aname_it                              AS name_it,
       s.is_extended,
       e.ilicode                               AS category_code,
       NULLIF(btrim(s.url), '')                AS url,
       ST_Transform(s.koordinaten, 4326)::geometry(Point, 4326) AS geom
FROM isos_site_src s
LEFT JOIN kg_isos.siedkat e ON e.t_id = s.siedlungskategorie;
ALTER TABLE kg.settlement_site ADD PRIMARY KEY (site_id);
CREATE INDEX ON kg.settlement_site USING gist (geom);

-- SiedKat is an enumeration (table siedkat); the catalogue SiedKatListe only adds
-- the multilingual definition of each value (its Code points at the enumeration).
CREATE TABLE kg.isos_settlement_category AS
SELECT e.ilicode AS code, l.adefinition_de AS label_de, l.adefinition_fr AS label_fr,
       l.adefinition_it AS label_it
FROM kg_isos.siedkat e
LEFT JOIN kg_isos.siedkatliste l ON l.acode = e.t_id;
ALTER TABLE kg.isos_settlement_category ADD PRIMARY KEY (code);

CREATE TABLE kg.settlement_site_canton AS
SELECT DISTINCT s.id AS site_id, c.ilicode AS canton_code,
       CASE WHEN c.itfcode BETWEEN 0 AND 25 THEN c.itfcode + 1 END AS canton_bfs
FROM kg_isos.kanton k
JOIN isos_site_src s ON s.t_id = COALESCE(k.ortsbild_kantone, k.isos_v2isos_ortsbild_kantone)
JOIN kg_isos.chcantoncode c ON c.t_id = k.acode;

CREATE TABLE kg.settlement_site_municipality AS
SELECT DISTINCT s.id AS site_id, COALESCE(g.aname_de, g.aname) AS municipality
FROM kg_isos.gemeinde g
JOIN isos_site_src s ON s.t_id = COALESCE(g.ortsbild_gemeinde, g.isos_v2isos_ortsbild_gemeinde)
WHERE COALESCE(g.aname_de, g.aname) IS NOT NULL;

-- Perimeter of the extended sites: the parts unioned into one valid multipolygon,
-- as in the course's own SQL exercise (sql/QUERIES_KGS_ISOS_DATA.sql, task 5).
CREATE TABLE kg.settlement_site_perimeter AS
SELECT s.id AS site_id,
       ST_Multi(ST_CollectionExtract(ST_MakeValid(ST_Transform(
         ST_UnaryUnion(ST_Collect(ST_CurveToLine(p.perimeter))), 4326)), 3))::geometry(MultiPolygon, 4326) AS geom
FROM kg_isos.geometrie_perimeter p
JOIN isos_site_src s ON s.t_id = p.isos_v2isos_ortsbild_geometrie_perimeter
GROUP BY s.id;
ALTER TABLE kg.settlement_site_perimeter ADD PRIMARY KEY (site_id);
CREATE INDEX ON kg.settlement_site_perimeter USING gist (geom);

-- ------------------------------------------------------------------- grants
GRANT USAGE ON SCHEMA kg TO kg_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA kg TO kg_reader;
ANALYZE kg.cultural_property;
ANALYZE kg.settlement_site;
ANALYZE kg.settlement_site_perimeter;

COMMIT;
