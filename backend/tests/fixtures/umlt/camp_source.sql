BEGIN TRANSACTION;
CREATE TABLE T_ILI2DB_ATTRNAME (
  IliName TEXT(1024) NOT NULL
  ,SqlName TEXT(1024) NOT NULL
  ,ColOwner TEXT(1024) NOT NULL
  ,Target TEXT(1024) NULL
  ,CONSTRAINT T_ILI2DB_ATTRNAME_ColOwner_SqlName_key UNIQUE (ColOwner,SqlName)
  ,PRIMARY KEY (ColOwner,SqlName)
);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Camp_Register.Register.operator.phone','phone','operator',NULL);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Camp_Register.Register.site.cat','cat','site',NULL);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Camp_Register.Register.site.open_from','open_from','site',NULL);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Camp_Register.Register.site.label','label','site',NULL);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Camp_Register.Register.operator.op_name','op_name','operator',NULL);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Camp_Register.Register.site.name','aname','site',NULL);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Camp_Register.Register.site.size_a','size_a','site',NULL);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Camp_Register.Register.site.site_no','site_no','site',NULL);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Camp_Register.Register.siteOperator.run_by','run_by','site','operator');
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Camp_Register.Register.site.facilities','facilities','site',NULL);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Camp_Register.Register.site_boundary.geom','geom','site_boundary',NULL);
CREATE TABLE T_ILI2DB_BASKET (
  T_Id INTEGER NOT NULL PRIMARY KEY
  ,dataset INTEGER NULL
  ,topic TEXT(200) NOT NULL
  ,T_Ili_Tid TEXT(200) NULL
  ,attachmentKey TEXT(200) NOT NULL
  ,domains TEXT(1024) NULL
);
INSERT INTO "T_ILI2DB_BASKET" VALUES(3,1,'Camp_Register.Register',NULL,'Camp_Register.xtf-3','');
CREATE TABLE T_ILI2DB_CLASSNAME (
  IliName TEXT(1024) NOT NULL PRIMARY KEY
  ,SqlName TEXT(1024) NOT NULL
);
INSERT INTO "T_ILI2DB_CLASSNAME" VALUES('Camp_Register.Register.operator','operator');
INSERT INTO "T_ILI2DB_CLASSNAME" VALUES('Camp_Register.Register.site','site');
INSERT INTO "T_ILI2DB_CLASSNAME" VALUES('Camp_Register.Register.siteOperator','siteoperator');
INSERT INTO "T_ILI2DB_CLASSNAME" VALUES('Camp_Register.Register.site_boundary','site_boundary');
CREATE TABLE T_ILI2DB_COLUMN_PROP (
  tablename TEXT(255) NOT NULL
  ,subtype TEXT(255) NULL
  ,columnname TEXT(255) NOT NULL
  ,tag TEXT(1024) NOT NULL
  ,setting TEXT(8000) NOT NULL
);
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('site',NULL,'run_by','ch.ehi.ili2db.foreignKey','operator');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('site',NULL,'aname','ch.ehi.ili2db.typeKind','TEXT');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('site',NULL,'facilities','ch.ehi.ili2db.typeKind','TEXT');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('operator',NULL,'op_name','ch.ehi.ili2db.typeKind','TEXT');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('site',NULL,'site_no','ch.ehi.ili2db.typeKind','TEXT');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('site_boundary',NULL,'geom','ch.ehi.ili2db.coordDimension','2');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('site_boundary',NULL,'geom','ch.ehi.ili2db.c1Max','2690000.00');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('site_boundary',NULL,'geom','ch.ehi.ili2db.c2Max','1250000.00');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('site_boundary',NULL,'geom','ch.ehi.ili2db.geomType','LINESTRING');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('site_boundary',NULL,'geom','ch.ehi.ili2db.c1Min','2680000.00');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('site_boundary',NULL,'geom','ch.ehi.ili2db.c2Min','1240000.00');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('site_boundary',NULL,'geom','ch.ehi.ili2db.typeKind','POLYLINE');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('site_boundary',NULL,'geom','ch.ehi.ili2db.srid','2056');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('site',NULL,'label','ch.ehi.ili2db.coordDimension','2');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('site',NULL,'label','ch.ehi.ili2db.c1Max','2690000.00');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('site',NULL,'label','ch.ehi.ili2db.c2Max','1250000.00');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('site',NULL,'label','ch.ehi.ili2db.geomType','POINT');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('site',NULL,'label','ch.ehi.ili2db.c1Min','2680000.00');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('site',NULL,'label','ch.ehi.ili2db.c2Min','1240000.00');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('site',NULL,'label','ch.ehi.ili2db.typeKind','COORD');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('site',NULL,'label','ch.ehi.ili2db.srid','2056');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('site',NULL,'cat','ch.ehi.ili2db.typeKind','NUMERIC');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('operator',NULL,'phone','ch.ehi.ili2db.typeKind','TEXT');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('site',NULL,'open_from','ch.ehi.ili2db.typeKind','TEXT');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('site',NULL,'size_a','ch.ehi.ili2db.unit','a');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('site',NULL,'size_a','ch.ehi.ili2db.typeKind','NUMERIC');
CREATE TABLE T_ILI2DB_DATASET (
  T_Id INTEGER NOT NULL PRIMARY KEY
  ,datasetName TEXT(200) NULL
  ,CONSTRAINT T_ILI2DB_DATASET_datasetName_key UNIQUE (datasetName)
);
INSERT INTO "T_ILI2DB_DATASET" VALUES(1,'Camp_Register.xtf-1');
CREATE TABLE T_ILI2DB_INHERITANCE (
  thisClass TEXT(1024) NOT NULL PRIMARY KEY
  ,baseClass TEXT(1024) NULL
);
INSERT INTO "T_ILI2DB_INHERITANCE" VALUES('Camp_Register.Register.site',NULL);
INSERT INTO "T_ILI2DB_INHERITANCE" VALUES('Camp_Register.Register.operator',NULL);
INSERT INTO "T_ILI2DB_INHERITANCE" VALUES('Camp_Register.Register.siteOperator',NULL);
INSERT INTO "T_ILI2DB_INHERITANCE" VALUES('Camp_Register.Register.site_boundary',NULL);
CREATE TABLE T_ILI2DB_META_ATTRS (
  ilielement TEXT(255) NOT NULL
  ,attr_name TEXT(1024) NOT NULL
  ,attr_value TEXT(8000) NOT NULL
);
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Camp_Register.Register.site.size_a','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Camp_Register.Register.site.size_a','ili2db.ili.attrCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Camp_Register.Register.site.facilities','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Camp_Register.Register.site.facilities','ili2db.ili.attrCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Camp_Register.Register.site.label','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Camp_Register.Register.site.label','ili2db.ili.attrCardinalityMin','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Camp_Register.Register.site.open_from','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Camp_Register.Register.site.open_from','ili2db.ili.attrCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Camp_Register.Register.site.name','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Camp_Register.Register.site.name','ili2db.ili.attrCardinalityMin','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Camp_Register.Register.siteOperator.run_by','ili2db.ili.assocCardinalityMin','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Camp_Register.Register.siteOperator.run_by','ili2db.ili.assocCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Camp_Register.Register.siteOperator.run_by','ili2db.ili.assocKind','ASSOCIATE');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Camp_Register.Register.operator.phone','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Camp_Register.Register.operator.phone','ili2db.ili.attrCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Camp_Register','ili2db.ili.lang','en');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Camp_Register.Register.site_boundary.geom','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Camp_Register.Register.site_boundary.geom','ili2db.ili.attrCardinalityMin','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Camp_Register.Register.siteOperator.runs','ili2db.ili.assocCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Camp_Register.Register.siteOperator.runs','ili2db.ili.assocCardinalityMax','*');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Camp_Register.Register.siteOperator.runs','ili2db.ili.assocKind','ASSOCIATE');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Camp_Register.Register','ili2db.ili.topicClasses','operator site site_boundary');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Camp_Register.Register.operator.op_name','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Camp_Register.Register.operator.op_name','ili2db.ili.attrCardinalityMin','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Camp_Register.Register.site.site_no','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Camp_Register.Register.site.site_no','ili2db.ili.attrCardinalityMin','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Camp_Register.Register.site.cat','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Camp_Register.Register.site.cat','ili2db.ili.attrCardinalityMin','1');
CREATE TABLE T_ILI2DB_MODEL (
  filename TEXT(250) NOT NULL
  ,iliversion TEXT(3) NOT NULL
  ,modelName TEXT NOT NULL
  ,content TEXT NOT NULL
  ,importDate DATETIME NOT NULL
  ,CONSTRAINT T_ILI2DB_MODEL_modelName_iliversion_key UNIQUE (modelName,iliversion)
  ,PRIMARY KEY (modelName,iliversion)
);
INSERT INTO "T_ILI2DB_MODEL" VALUES('Camp_Register.ili','2.3','Camp_Register','INTERLIS 2.3;

/* Demo source model for the page "Semantic transformation" (UMLT / mdWFS).

   A cantonal register of campsites, modelled the way a system that grew over
   decades would hold it: perimeters as boundary lines plus a label point,
   categories as numeric codes, dates and lists as free text.

   Not used in any exercise. Its counterpart is Tourism_Map.ili. */

MODEL Camp_Register (en)
  AT "http://www.gis.ethz.ch"
  VERSION "2026-11-19" =

    UNIT
      SquareMeter [m2] = (INTERLIS.m * INTERLIS.m);
      Are [a] = 100 [m2];

    DOMAIN
      RegCoord = COORD 2680000.00 .. 2690000.00,
                       1240000.00 .. 1250000.00,
                       ROTATION 2 -> 1;

    TOPIC Register =

      !! The perimeter of a site is not stored with the site: all boundary
      !! lines lie here, and a site only knows a point inside its perimeter.
      CLASS site_boundary =
        geom : MANDATORY POLYLINE WITH (STRAIGHTS) VERTEX RegCoord;
      END site_boundary;

      CLASS operator =
        op_name : MANDATORY TEXT*40;
        phone : TEXT*20;
      END operator;

      CLASS site =
        label : MANDATORY RegCoord;
        site_no : MANDATORY TEXT*6;
        name : MANDATORY TEXT*40;
        !! 0 = closed down, 1 = simple ... 5 = five stars
        cat : MANDATORY 0 .. 5;
        size_a : 0.00 .. 99999.00 [a];
        !! opening day of the season, written YYYYMMDD
        open_from : TEXT*8;
        !! what the site offers, separated by semicolons
        facilities : TEXT*60;
      END site;

      ASSOCIATION siteOperator =
        run_by -- {1} operator;
        runs -- {0..*} site;
      END siteOperator;

    END Register;

  END Camp_Register.
',1795262964822);
CREATE TABLE T_ILI2DB_SETTINGS (
  tag TEXT(60) NOT NULL PRIMARY KEY
  ,setting TEXT(8000) NULL
);
INSERT INTO "T_ILI2DB_SETTINGS" VALUES('ch.ehi.ili2db.createMetaInfo','True');
INSERT INTO "T_ILI2DB_SETTINGS" VALUES('ch.ehi.ili2db.SqlNull','enable');
INSERT INTO "T_ILI2DB_SETTINGS" VALUES('ch.interlis.ili2c.ilidirs','.');
INSERT INTO "T_ILI2DB_SETTINGS" VALUES('ch.ehi.ili2db.TidHandling','property');
INSERT INTO "T_ILI2DB_SETTINGS" VALUES('ch.ehi.ili2db.arrayTrafo','coalesce');
INSERT INTO "T_ILI2DB_SETTINGS" VALUES('ch.ehi.ili2db.localisedTrafo','expand');
INSERT INTO "T_ILI2DB_SETTINGS" VALUES('ch.ehi.ili2db.jsonTrafo','coalesce');
INSERT INTO "T_ILI2DB_SETTINGS" VALUES('ch.ehi.ili2db.sender','ili2gpkg-5.4.0-08c40fc2fa6fcb5c19f4e262f68523c0eb4b8429');
INSERT INTO "T_ILI2DB_SETTINGS" VALUES('ch.ehi.ili2db.BasketHandling','readWrite');
INSERT INTO "T_ILI2DB_SETTINGS" VALUES('ch.ehi.ili2db.defaultSrsCode','2056');
INSERT INTO "T_ILI2DB_SETTINGS" VALUES('ch.ehi.ili2db.defaultSrsAuthority','EPSG');
INSERT INTO "T_ILI2DB_SETTINGS" VALUES('ch.ehi.ili2db.maxSqlNameLength','60');
INSERT INTO "T_ILI2DB_SETTINGS" VALUES('ch.ehi.ili2db.inheritanceTrafo','smart1');
INSERT INTO "T_ILI2DB_SETTINGS" VALUES('ch.ehi.ili2db.catalogueRefTrafo','coalesce');
INSERT INTO "T_ILI2DB_SETTINGS" VALUES('ch.ehi.ili2db.geomAttrPerTable','oneGeomAttrPerTable');
INSERT INTO "T_ILI2DB_SETTINGS" VALUES('ch.ehi.ili2db.StrokeArcs','enable');
INSERT INTO "T_ILI2DB_SETTINGS" VALUES('ch.ehi.ili2db.multiPointTrafo','coalesce');
INSERT INTO "T_ILI2DB_SETTINGS" VALUES('ch.ehi.ili2db.multiLineTrafo','coalesce');
INSERT INTO "T_ILI2DB_SETTINGS" VALUES('ch.ehi.ili2db.structTrafo','expand');
INSERT INTO "T_ILI2DB_SETTINGS" VALUES('ch.ehi.ili2db.multiSurfaceTrafo','coalesce');
INSERT INTO "T_ILI2DB_SETTINGS" VALUES('ch.ehi.ili2db.multilingualTrafo','expand');
CREATE TABLE T_ILI2DB_TABLE_PROP (
  tablename TEXT(255) NOT NULL
  ,tag TEXT(1024) NOT NULL
  ,setting TEXT(8000) NOT NULL
);
INSERT INTO "T_ILI2DB_TABLE_PROP" VALUES('site_boundary','ch.ehi.ili2db.tableKind','CLASS');
INSERT INTO "T_ILI2DB_TABLE_PROP" VALUES('site','ch.ehi.ili2db.tableKind','CLASS');
INSERT INTO "T_ILI2DB_TABLE_PROP" VALUES('operator','ch.ehi.ili2db.tableKind','CLASS');
CREATE TABLE T_ILI2DB_TRAFO (
  iliname TEXT(1024) NOT NULL
  ,tag TEXT(1024) NOT NULL
  ,setting TEXT(1024) NOT NULL
);
INSERT INTO "T_ILI2DB_TRAFO" VALUES('Camp_Register.Register.operator','ch.ehi.ili2db.inheritance','newClass');
INSERT INTO "T_ILI2DB_TRAFO" VALUES('Camp_Register.Register.site','ch.ehi.ili2db.inheritance','newClass');
INSERT INTO "T_ILI2DB_TRAFO" VALUES('Camp_Register.Register.siteOperator','ch.ehi.ili2db.inheritance','embedded');
INSERT INTO "T_ILI2DB_TRAFO" VALUES('Camp_Register.Register.site_boundary','ch.ehi.ili2db.inheritance','newClass');
CREATE TABLE T_KEY_OBJECT (
  T_Key TEXT(30) NOT NULL PRIMARY KEY
  ,T_LastUniqueId INTEGER NOT NULL
  ,T_LastChange DATETIME NOT NULL
  ,T_CreateDate DATETIME NOT NULL
  ,T_User TEXT(40) NOT NULL
);
INSERT INTO "T_KEY_OBJECT" VALUES('T_Id',21,1795262966169,1795262966167,'');
CREATE TABLE gpkg_contents ( table_name TEXT NOT NULL PRIMARY KEY, data_type TEXT NOT NULL, identifier TEXT UNIQUE, description TEXT DEFAULT '', last_change DATETIME NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now' )), min_x DOUBLE, min_y DOUBLE, max_x DOUBLE, max_y DOUBLE, srs_id INTEGER, CONSTRAINT fk_gc_r_srs_id FOREIGN KEY (srs_id) REFERENCES gpkg_spatial_ref_sys(srs_id));
INSERT INTO "gpkg_contents" VALUES('site_boundary','features','site_boundary',NULL,'2026-11-21T13:09:24.804Z',2680000.0,1240000.0,2690000.0,1250000.0,2056);
INSERT INTO "gpkg_contents" VALUES('operator','attributes','operator',NULL,'2026-11-21T13:09:24.804Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('site','features','site',NULL,'2026-11-21T13:09:24.804Z',2680000.0,1240000.0,2690000.0,1250000.0,2056);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_BASKET','attributes','T_ILI2DB_BASKET',NULL,'2026-11-21T13:09:24.804Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_DATASET','attributes','T_ILI2DB_DATASET',NULL,'2026-11-21T13:09:24.804Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_INHERITANCE','attributes','T_ILI2DB_INHERITANCE',NULL,'2026-11-21T13:09:24.804Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_SETTINGS','attributes','T_ILI2DB_SETTINGS',NULL,'2026-11-21T13:09:24.804Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_TRAFO','attributes','T_ILI2DB_TRAFO',NULL,'2026-11-21T13:09:24.804Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_MODEL','attributes','T_ILI2DB_MODEL',NULL,'2026-11-21T13:09:24.804Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_CLASSNAME','attributes','T_ILI2DB_CLASSNAME',NULL,'2026-11-21T13:09:24.804Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_ATTRNAME','attributes','T_ILI2DB_ATTRNAME',NULL,'2026-11-21T13:09:24.804Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_COLUMN_PROP','attributes','T_ILI2DB_COLUMN_PROP',NULL,'2026-11-21T13:09:24.804Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_TABLE_PROP','attributes','T_ILI2DB_TABLE_PROP',NULL,'2026-11-21T13:09:24.804Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_KEY_OBJECT','attributes','T_KEY_OBJECT',NULL,'2026-11-21T13:09:24.804Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_META_ATTRS','attributes','T_ILI2DB_META_ATTRS',NULL,'2026-11-21T13:09:24.804Z',NULL,NULL,NULL,NULL,NULL);
CREATE TABLE gpkg_data_column_constraints (  constraint_name TEXT NOT NULL,  constraint_type TEXT NOT NULL,  value TEXT,  min NUMERIC,  min_is_inclusive BOOLEAN,  max NUMERIC,  max_is_inclusive BOOLEAN,  description TEXT,  CONSTRAINT gdcc_ntv UNIQUE (constraint_name, constraint_type, value));
CREATE TABLE gpkg_data_columns (table_name TEXT NOT NULL, column_name TEXT NOT NULL,  name TEXT UNIQUE,  title TEXT,  description TEXT,  mime_type TEXT,  constraint_name TEXT,  CONSTRAINT pk_gdc PRIMARY KEY (table_name, column_name),  CONSTRAINT fk_gdc_tn FOREIGN KEY (table_name) REFERENCES gpkg_contents(table_name));
CREATE TABLE gpkg_extensions (table_name TEXT,column_name TEXT,extension_name TEXT NOT NULL,definition TEXT NOT NULL,scope TEXT NOT NULL,CONSTRAINT ge_tce UNIQUE (table_name, column_name, extension_name));
INSERT INTO "gpkg_extensions" VALUES('gpkg_data_columns','','gpkg_schema','http://www.geopackage.org/spec120/#extension_schema','read-write');
INSERT INTO "gpkg_extensions" VALUES('gpkg_data_column_constraints','','gpkg_schema','http://www.geopackage.org/spec120/#extension_schema','read-write');
CREATE TABLE gpkg_geometry_columns ( table_name TEXT NOT NULL, column_name TEXT NOT NULL, geometry_type_name TEXT NOT NULL, srs_id INTEGER NOT NULL, z TINYINT NOT NULL, m TINYINT NOT NULL, CONSTRAINT pk_geom_cols PRIMARY KEY (table_name, column_name), CONSTRAINT uk_gc_table_name UNIQUE (table_name), CONSTRAINT fk_gc_tn FOREIGN KEY (table_name) REFERENCES gpkg_contents(table_name), CONSTRAINT fk_gc_srs FOREIGN KEY (srs_id) REFERENCES gpkg_spatial_ref_sys (srs_id));
INSERT INTO "gpkg_geometry_columns" VALUES('site_boundary','geom','LINESTRING',2056,0,0);
INSERT INTO "gpkg_geometry_columns" VALUES('site','label','POINT',2056,0,0);
CREATE TABLE gpkg_spatial_ref_sys ( srs_name TEXT NOT NULL, srs_id INTEGER NOT NULL PRIMARY KEY, organization TEXT NOT NULL, organization_coordsys_id INTEGER NOT NULL, definition TEXT NOT NULL, description TEXT);
INSERT INTO "gpkg_spatial_ref_sys" VALUES('Undefined',-1,'NONE',-1,'Undefined',NULL);
INSERT INTO "gpkg_spatial_ref_sys" VALUES('Undefined',0,'NONE',0,'Undefined',NULL);
INSERT INTO "gpkg_spatial_ref_sys" VALUES('CH1903+ / LV95',2056,'EPSG',2056,'PROJCS["CH1903+ / LV95",GEOGCS["CH1903+",DATUM["CH1903+",SPHEROID["Bessel 1841",6377397.155,299.1528128,AUTHORITY["EPSG","7004"]],TOWGS84[674.374,15.056,405.346,0,0,0,0],AUTHORITY["EPSG","6150"]],PRIMEM["Greenwich",0,AUTHORITY["EPSG","8901"]],UNIT["degree",0.0174532925199433,AUTHORITY["EPSG","9122"]],AUTHORITY["EPSG","4150"]],PROJECTION["Hotine_Oblique_Mercator_Azimuth_Center"],PARAMETER["latitude_of_center",46.95240555555556],PARAMETER["longitude_of_center",7.439583333333333],PARAMETER["azimuth",90],PARAMETER["rectified_grid_angle",90],PARAMETER["scale_factor",1],PARAMETER["false_easting",2600000],PARAMETER["false_northing",1200000],UNIT["metre",1,AUTHORITY["EPSG","9001"]],AXIS["Y",EAST],AXIS["X",NORTH],AUTHORITY["EPSG","2056"]]',NULL);
INSERT INTO "gpkg_spatial_ref_sys" VALUES('MAGNA-SIRGAS / Colombia Bogota zone',3116,'EPSG',3116,'PROJCS["MAGNA-SIRGAS / Colombia Bogota zone",GEOGCS["MAGNA-SIRGAS",DATUM["Marco_Geocentrico_Nacional_de_Referencia",SPHEROID["GRS 1980",6378137,298.257222101,AUTHORITY["EPSG","7019"]],TOWGS84[0,0,0,0,0,0,0],AUTHORITY["EPSG","6686"]],PRIMEM["Greenwich",0,AUTHORITY["EPSG","8901"]],UNIT["degree",0.0174532925199433,AUTHORITY["EPSG","9122"]],AUTHORITY["EPSG","4686"]],PROJECTION["Transverse_Mercator"],PARAMETER["latitude_of_origin",4.596200416666666],PARAMETER["central_meridian",-74.07750791666666],PARAMETER["scale_factor",1],PARAMETER["false_easting",1000000],PARAMETER["false_northing",1000000],UNIT["metre",1,AUTHORITY["EPSG","9001"]],AUTHORITY["EPSG","3116"]]',NULL);
INSERT INTO "gpkg_spatial_ref_sys" VALUES('WGS-84',4326,'EPSG',4326,'GEOGCS["WGS 84",DATUM["WGS_1984",SPHEROID["WGS 84",6378137,298.257223563,AUTHORITY["EPSG","7030"]],AUTHORITY["EPSG","6326"]],PRIMEM["Greenwich",0,AUTHORITY["EPSG","8901"]],UNIT["degree",0.0174532925199433,AUTHORITY["EPSG","9122"]],AUTHORITY["EPSG","4326"]]',NULL);
INSERT INTO "gpkg_spatial_ref_sys" VALUES('MAGNA-SIRGAS',4686,'EPSG',4686,'GEOGCS["MAGNA-SIRGAS",DATUM["Marco_Geocentrico_Nacional_de_Referencia",SPHEROID["GRS 1980",6378137,298.257222101,AUTHORITY["EPSG","7019"]],TOWGS84[0,0,0,0,0,0,0],AUTHORITY["EPSG","6686"]],PRIMEM["Greenwich",0,AUTHORITY["EPSG","8901"]],UNIT["degree",0.0174532925199433,AUTHORITY["EPSG","9122"]],AUTHORITY["EPSG","4686"]]',NULL);
INSERT INTO "gpkg_spatial_ref_sys" VALUES('MAGNA-SIRGAS / CTM12',9377,'EPSG',9377,'PROJCRS["MAGNA-SIRGAS / CTM12", BASEGEOGCRS["MAGNA-SIRGAS", DATUM["Marco Geocentrico Nacional de Referencia", ELLIPSOID["GRS 1980",6378137,298.257222101, LENGTHUNIT["metre",1]]], PRIMEM["Greenwich",0, ANGLEUNIT["degree",0.0174532925199433]], ID["EPSG",4686]], CONVERSION["Colombia Transverse Mercator", METHOD["Transverse Mercator", ID["EPSG",9807]], PARAMETER["Latitude of natural origin",4, ANGLEUNIT["degree",0.0174532925199433], ID["EPSG",8801]], PARAMETER["Longitude of natural origin",-73, ANGLEUNIT["degree",0.0174532925199433], ID["EPSG",8802]], PARAMETER["Scale factor at natural origin",0.9992, SCALEUNIT["unity",1], ID["EPSG",8805]], PARAMETER["False easting",5000000, LENGTHUNIT["metre",1], ID["EPSG",8806]], PARAMETER["False northing",2000000, LENGTHUNIT["metre",1], ID["EPSG",8807]]], CS[Cartesian,2], AXIS["northing (N)",north, ORDER[1], LENGTHUNIT["metre",1]], AXIS["easting (E)",east, ORDER[2], LENGTHUNIT["metre",1]], USAGE[ SCOPE["unknown"], AREA["Colombia"], BBOX[-4.23,-84.77,15.51,-66.87]], ID["EPSG",9377]]',NULL);
INSERT INTO "gpkg_spatial_ref_sys" VALUES('CH1903 / LV03',21781,'EPSG',21781,'PROJCS["CH1903 / LV03",GEOGCS["CH1903",DATUM["CH1903",SPHEROID["Bessel 1841",6377397.155,299.1528128,AUTHORITY["EPSG","7004"]],TOWGS84[674.374,15.056,405.346,0,0,0,0],AUTHORITY["EPSG","6149"]],PRIMEM["Greenwich",0,AUTHORITY["EPSG","8901"]],UNIT["degree",0.0174532925199433,AUTHORITY["EPSG","9122"]],AUTHORITY["EPSG","4149"]],UNIT["metre",1,AUTHORITY["EPSG","9001"]],PROJECTION["Hotine_Oblique_Mercator_Azimuth_Center"],PARAMETER["latitude_of_center",46.95240555555556],PARAMETER["longitude_of_center",7.439583333333333],PARAMETER["azimuth",90],PARAMETER["rectified_grid_angle",90],PARAMETER["scale_factor",1],PARAMETER["false_easting",600000],PARAMETER["false_northing",200000],AUTHORITY["EPSG","21781"],AXIS["Y",EAST],AXIS["X",NORTH]]',NULL);
INSERT INTO "gpkg_spatial_ref_sys" VALUES('WGS 84 / UTM zone 35N',32635,'EPSG',32635,'PROJCS["WGS 84 / UTM zone 35N",GEOGCS["WGS 84",DATUM["WGS_1984",SPHEROID["WGS 84",6378137,298.257223563,AUTHORITY["EPSG","7030"]],AUTHORITY["EPSG","6326"]],PRIMEM["Greenwich",0,AUTHORITY["EPSG","8901"]],UNIT["degree",0.0174532925199433,AUTHORITY["EPSG","9122"]],AUTHORITY["EPSG","4326"]],PROJECTION["Transverse_Mercator"],PARAMETER["latitude_of_origin",0],PARAMETER["central_meridian",27],PARAMETER["scale_factor",0.9996],PARAMETER["false_easting",500000],PARAMETER["false_northing",0],UNIT["metre",1,AUTHORITY["EPSG","9001"]],AXIS["Easting",EAST],AXIS["Northing",NORTH],AUTHORITY["EPSG","32635"]]',NULL);
CREATE TABLE operator (
  T_Id INTEGER NOT NULL PRIMARY KEY
  ,T_basket INTEGER NOT NULL
  ,T_Ili_Tid TEXT(200) NULL
  ,op_name TEXT(40) NULL
  ,phone TEXT(20) NULL
);
INSERT INTO "operator" VALUES(9,3,'o1','Seeblick Camping AG','+41 00 000 00 01');
INSERT INTO "operator" VALUES(10,3,'o2','Gemeinde Musterwil',NULL);
CREATE TABLE site (
  T_Id INTEGER NOT NULL PRIMARY KEY
  ,T_basket INTEGER NOT NULL
  ,T_Ili_Tid TEXT(200) NULL
  ,label POINT NULL
  ,site_no TEXT(6) NULL
  ,aname TEXT(40) NULL
  ,cat INTEGER NULL
  ,size_a DOUBLE NULL
  ,open_from TEXT(8) NULL
  ,facilities TEXT(60) NULL
  ,run_by INTEGER NULL
);
INSERT INTO "site" VALUES(11,3,'s1',X'475000020000080841447A670000000041447A67000000004132FF93000000004132FF9300000000000000000141447A67000000004132FF9300000000','C-0101','Seeblick',4,330.0,'20260401','shop;pool;wifi',9);
INSERT INTO "site" VALUES(12,3,'s2',X'475000020000080841447A670000000041447A67000000004133000B000000004133000B00000000000000000141447A67000000004133000B00000000','C-0102','Seeblick Nord',2,198.0,'20260501','wifi',9);
INSERT INTO "site" VALUES(13,3,'s3',X'475000020000080841447C3A8000000041447C3A80000000413303C600000000413303C600000000000000000141447C3A80000000413303C600000000','C-0201','Waldrand',1,261.0,NULL,NULL,10);
INSERT INTO "site" VALUES(14,3,'s4',X'475000020000080841447E630000000041447E63000000004133079A000000004133079A00000000000000000141447E63000000004133079A00000000','C-0202','Alpenrose',5,780.0,'20260315','shop;pool;wifi;sauna;restaurant',10);
INSERT INTO "site" VALUES(15,3,'s5',X'4750000200000808414480228000000041448022800000004132F79B000000004132F79B00000000000000000141448022800000004132F79B00000000','C-0301','Alte Muehle',0,63.0,NULL,NULL,10);
CREATE TABLE site_boundary (
  T_Id INTEGER NOT NULL PRIMARY KEY
  ,T_basket INTEGER NOT NULL
  ,T_Ili_Tid TEXT(200) NULL
  ,geom LINESTRING NULL
);
INSERT INTO "site_boundary" VALUES(4,3,'sb1',X'475000020000080841447A300000000041447A9E000000004132FF48000000004132FFDE0000000000000000020000000541447A30000000004132FF480000000041447A9E000000004132FF480000000041447A9E000000004132FFDE0000000041447A30000000004132FFDE0000000041447A30000000004132FF4800000000');
INSERT INTO "site_boundary" VALUES(5,3,'sb2',X'475000020000080841447A300000000041447A9E000000004132FFDE00000000413300380000000000000000020000000441447A9E000000004132FFDE0000000041447A9E00000000413300380000000041447A3000000000413300380000000041447A30000000004132FFDE00000000');
INSERT INTO "site_boundary" VALUES(6,3,'sb3',X'475000020000080841447C240000000041447C7E000000004133033000000000413303F80000000000000000020000000741447C2400000000413303300000000041447C7E00000000413303300000000041447C7E000000004133038A0000000041447C51000000004133038A0000000041447C5100000000413303F80000000041447C2400000000413303F80000000041447C24000000004133033000000000');
INSERT INTO "site_boundary" VALUES(7,3,'sb4',X'475000020000080841447E180000000041447EAE0000000041330718000000004133081C0000000000000000020000000541447E1800000000413307180000000041447EAE00000000413307180000000041447EAE000000004133081C0000000041447E18000000004133081C0000000041447E18000000004133071800000000');
INSERT INTO "site_boundary" VALUES(8,3,'sb5',X'47500002000008084144800C0000000041448039000000004132F778000000004132F7BE000000000000000002000000054144800C000000004132F7780000000041448039000000004132F7780000000041448039000000004132F7BE000000004144800C000000004132F7BE000000004144800C000000004132F77800000000');
COMMIT;
