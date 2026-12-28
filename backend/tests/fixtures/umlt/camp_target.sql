BEGIN TRANSACTION;
CREATE TABLE T_ILI2DB_ATTRNAME (
  IliName TEXT(1024) NOT NULL
  ,SqlName TEXT(1024) NOT NULL
  ,ColOwner TEXT(1024) NOT NULL
  ,Target TEXT(1024) NULL
  ,CONSTRAINT T_ILI2DB_ATTRNAME_SqlName_ColOwner_key UNIQUE (SqlName,ColOwner)
  ,PRIMARY KEY (SqlName,ColOwner)
);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Tourism_Map.Camping.Campsite.Perimeter','perimeter','campsite',NULL);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Tourism_Map.Camping.Campsite.SeasonStart','seasonstart','campsite',NULL);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Tourism_Map.Camping.CampsiteProvider.Provider','provider','campsite','provider');
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Tourism_Map.Camping.Campsite.Name','aname','campsite',NULL);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Tourism_Map.Camping.Campsite.Category','category','campsite',NULL);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Tourism_Map.Camping.Campsite.Size','asize','campsite',NULL);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Tourism_Map.Camping.CampsiteFacility.Site','site','facility','campsite');
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Tourism_Map.Camping.Provider.Name','aname','provider',NULL);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Tourism_Map.Camping.Facility.Kind','akind','facility',NULL);
CREATE TABLE T_ILI2DB_BASKET (
  T_Id INTEGER NOT NULL PRIMARY KEY
  ,dataset INTEGER NULL
  ,topic TEXT(200) NOT NULL
  ,T_Ili_Tid TEXT(200) NULL
  ,attachmentKey TEXT(200) NOT NULL
  ,domains TEXT(1024) NULL
);
CREATE TABLE T_ILI2DB_CLASSNAME (
  IliName TEXT(1024) NOT NULL PRIMARY KEY
  ,SqlName TEXT(1024) NOT NULL
);
INSERT INTO "T_ILI2DB_CLASSNAME" VALUES('Tourism_Map.Camping.Provider','provider');
INSERT INTO "T_ILI2DB_CLASSNAME" VALUES('Tourism_Map.Camping.CampsiteFacility','campsitefacility');
INSERT INTO "T_ILI2DB_CLASSNAME" VALUES('Tourism_Map.Camping.Campsite','campsite');
INSERT INTO "T_ILI2DB_CLASSNAME" VALUES('Tourism_Map.Camping.CampsiteProvider','campsiteprovider');
INSERT INTO "T_ILI2DB_CLASSNAME" VALUES('Tourism_Map.Camping.Facility','facility');
CREATE TABLE T_ILI2DB_COLUMN_PROP (
  tablename TEXT(255) NOT NULL
  ,subtype TEXT(255) NULL
  ,columnname TEXT(255) NOT NULL
  ,tag TEXT(1024) NOT NULL
  ,setting TEXT(8000) NOT NULL
);
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('campsite',NULL,'asize','ch.ehi.ili2db.unit','ha');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('campsite',NULL,'asize','ch.ehi.ili2db.typeKind','NUMERIC');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('provider',NULL,'aname','ch.ehi.ili2db.typeKind','TEXT');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('campsite','campsite','category','ch.ehi.ili2db.enumDomain','Tourism_Map.Comfort');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('campsite',NULL,'provider','ch.ehi.ili2db.foreignKey','provider');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('facility',NULL,'site','ch.ehi.ili2db.foreignKey','campsite');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('campsite',NULL,'perimeter','ch.ehi.ili2db.coordDimension','2');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('campsite',NULL,'perimeter','ch.ehi.ili2db.c1Max','2690000.00');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('campsite',NULL,'perimeter','ch.ehi.ili2db.c2Max','1250000.00');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('campsite',NULL,'perimeter','ch.ehi.ili2db.geomType','POLYGON');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('campsite',NULL,'perimeter','ch.ehi.ili2db.c1Min','2680000.00');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('campsite',NULL,'perimeter','ch.ehi.ili2db.c2Min','1240000.00');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('campsite',NULL,'perimeter','ch.ehi.ili2db.typeKind','SURFACE');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('campsite',NULL,'perimeter','ch.ehi.ili2db.srid','2056');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('campsite',NULL,'seasonstart','ch.ehi.ili2db.typeKind','DATE');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('facility',NULL,'akind','ch.ehi.ili2db.typeKind','TEXT');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('campsite',NULL,'category','ch.ehi.ili2db.typeKind','ENUM');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('campsite',NULL,'aname','ch.ehi.ili2db.typeKind','TEXT');
CREATE TABLE T_ILI2DB_DATASET (
  T_Id INTEGER NOT NULL PRIMARY KEY
  ,datasetName TEXT(200) NULL
  ,CONSTRAINT T_ILI2DB_DATASET_datasetName_key UNIQUE (datasetName)
);
CREATE TABLE T_ILI2DB_INHERITANCE (
  thisClass TEXT(1024) NOT NULL PRIMARY KEY
  ,baseClass TEXT(1024) NULL
);
INSERT INTO "T_ILI2DB_INHERITANCE" VALUES('Tourism_Map.Camping.Facility',NULL);
INSERT INTO "T_ILI2DB_INHERITANCE" VALUES('Tourism_Map.Camping.Campsite',NULL);
INSERT INTO "T_ILI2DB_INHERITANCE" VALUES('Tourism_Map.Camping.CampsiteProvider',NULL);
INSERT INTO "T_ILI2DB_INHERITANCE" VALUES('Tourism_Map.Camping.CampsiteFacility',NULL);
INSERT INTO "T_ILI2DB_INHERITANCE" VALUES('Tourism_Map.Camping.Provider',NULL);
CREATE TABLE T_ILI2DB_META_ATTRS (
  ilielement TEXT(255) NOT NULL
  ,attr_name TEXT(1024) NOT NULL
  ,attr_value TEXT(8000) NOT NULL
);
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Tourism_Map.Camping.Campsite.SeasonStart','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Tourism_Map.Camping.Campsite.SeasonStart','ili2db.ili.attrCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Tourism_Map.Camping.Campsite.Size','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Tourism_Map.Camping.Campsite.Size','ili2db.ili.attrCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Tourism_Map.Camping.Facility.Kind','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Tourism_Map.Camping.Facility.Kind','ili2db.ili.attrCardinalityMin','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Tourism_Map.Camping.CampsiteFacility.Site','ili2db.ili.assocCardinalityMin','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Tourism_Map.Camping.CampsiteFacility.Site','ili2db.ili.assocCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Tourism_Map.Camping.CampsiteFacility.Site','ili2db.ili.assocKind','ASSOCIATE');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Tourism_Map.Camping.Campsite.Category','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Tourism_Map.Camping.Campsite.Category','ili2db.ili.attrCardinalityMin','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Tourism_Map.Camping','ili2db.ili.topicClasses','campsite facility provider');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Tourism_Map.Camping.Campsite.Perimeter','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Tourism_Map.Camping.Campsite.Perimeter','ili2db.ili.attrCardinalityMin','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Tourism_Map','ili2db.ili.lang','en');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Tourism_Map.Camping.Campsite.Name','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Tourism_Map.Camping.Campsite.Name','ili2db.ili.attrCardinalityMin','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Tourism_Map.Camping.CampsiteFacility.Offer','ili2db.ili.assocCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Tourism_Map.Camping.CampsiteFacility.Offer','ili2db.ili.assocCardinalityMax','*');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Tourism_Map.Camping.CampsiteFacility.Offer','ili2db.ili.assocKind','ASSOCIATE');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Tourism_Map.Camping.Provider.Name','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Tourism_Map.Camping.Provider.Name','ili2db.ili.attrCardinalityMin','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Tourism_Map.Camping.CampsiteProvider.Provider','ili2db.ili.assocCardinalityMin','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Tourism_Map.Camping.CampsiteProvider.Provider','ili2db.ili.assocCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Tourism_Map.Camping.CampsiteProvider.Provider','ili2db.ili.assocKind','ASSOCIATE');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Tourism_Map.Camping.CampsiteProvider.Campsite','ili2db.ili.assocCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Tourism_Map.Camping.CampsiteProvider.Campsite','ili2db.ili.assocCardinalityMax','*');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Tourism_Map.Camping.CampsiteProvider.Campsite','ili2db.ili.assocKind','ASSOCIATE');
CREATE TABLE T_ILI2DB_MODEL (
  filename TEXT(250) NOT NULL
  ,iliversion TEXT(3) NOT NULL
  ,modelName TEXT NOT NULL
  ,content TEXT NOT NULL
  ,importDate DATETIME NOT NULL
  ,CONSTRAINT T_ILI2DB_MODEL_modelName_iliversion_key UNIQUE (modelName,iliversion)
  ,PRIMARY KEY (modelName,iliversion)
);
INSERT INTO "T_ILI2DB_MODEL" VALUES('Tourism_Map.ili','2.3','Tourism_Map','INTERLIS 2.3;

/* Demo target model for the page "Semantic transformation" (UMLT / mdWFS).

   What a tourism office wants to publish about campsites: one surface per
   site, a category in words, the size in hectares, a real date, and one object
   per facility. Its counterpart is Camp_Register.ili. */

MODEL Tourism_Map (en)
  AT "http://www.gis.ethz.ch"
  VERSION "2026-11-19" =

    UNIT
      SquareMeter [m2] = (INTERLIS.m * INTERLIS.m);
      Hectare [ha] = 10000 [m2];

    DOMAIN
      MapCoord = COORD 2680000.00 .. 2690000.00,
                       1240000.00 .. 1250000.00,
                       ROTATION 2 -> 1;
      Comfort = (basic, standard, comfort, luxury);

    TOPIC Camping =

      CLASS Provider =
        Name : MANDATORY TEXT*40;
      END Provider;

      CLASS Campsite =
        Perimeter : MANDATORY SURFACE WITH (STRAIGHTS) VERTEX MapCoord
          WITHOUT OVERLAPS > 0.10;
        Name : MANDATORY TEXT*40;
        Category : MANDATORY Comfort;
        Size : 0.000 .. 999.999 [ha];
        SeasonStart : INTERLIS.XMLDate;
      END Campsite;

      CLASS Facility =
        Kind : MANDATORY TEXT*20;
      END Facility;

      ASSOCIATION CampsiteProvider =
        Provider -- {1} Provider;
        Campsite -- {0..*} Campsite;
      END CampsiteProvider;

      ASSOCIATION CampsiteFacility =
        Site -- {1} Campsite;
        Offer -- {0..*} Facility;
      END CampsiteFacility;

    END Camping;

  END Tourism_Map.
',1795262967550);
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
INSERT INTO "T_ILI2DB_TABLE_PROP" VALUES('provider','ch.ehi.ili2db.tableKind','CLASS');
INSERT INTO "T_ILI2DB_TABLE_PROP" VALUES('campsite','ch.ehi.ili2db.tableKind','CLASS');
INSERT INTO "T_ILI2DB_TABLE_PROP" VALUES('facility','ch.ehi.ili2db.tableKind','CLASS');
CREATE TABLE T_ILI2DB_TRAFO (
  iliname TEXT(1024) NOT NULL
  ,tag TEXT(1024) NOT NULL
  ,setting TEXT(1024) NOT NULL
);
INSERT INTO "T_ILI2DB_TRAFO" VALUES('Tourism_Map.Camping.Provider','ch.ehi.ili2db.inheritance','newClass');
INSERT INTO "T_ILI2DB_TRAFO" VALUES('Tourism_Map.Camping.CampsiteFacility','ch.ehi.ili2db.inheritance','embedded');
INSERT INTO "T_ILI2DB_TRAFO" VALUES('Tourism_Map.Camping.Campsite','ch.ehi.ili2db.inheritance','newClass');
INSERT INTO "T_ILI2DB_TRAFO" VALUES('Tourism_Map.Camping.CampsiteProvider','ch.ehi.ili2db.inheritance','embedded');
INSERT INTO "T_ILI2DB_TRAFO" VALUES('Tourism_Map.Camping.Facility','ch.ehi.ili2db.inheritance','newClass');
CREATE TABLE T_KEY_OBJECT (
  T_Key TEXT(30) NOT NULL PRIMARY KEY
  ,T_LastUniqueId INTEGER NOT NULL
  ,T_LastChange DATETIME NOT NULL
  ,T_CreateDate DATETIME NOT NULL
  ,T_User TEXT(40) NOT NULL
);
CREATE TABLE campsite (
  T_Id INTEGER NOT NULL PRIMARY KEY
  ,T_Ili_Tid TEXT(200) NULL
  ,perimeter POLYGON NULL
  ,aname TEXT(40) NULL
  ,category TEXT(255) NULL
  ,asize DOUBLE NULL
  ,seasonstart DATE NULL
  ,provider INTEGER NULL
);
CREATE TABLE facility (
  T_Id INTEGER NOT NULL PRIMARY KEY
  ,T_Ili_Tid TEXT(200) NULL
  ,akind TEXT(20) NULL
  ,site INTEGER NULL
);
CREATE TABLE gpkg_contents ( table_name TEXT NOT NULL PRIMARY KEY, data_type TEXT NOT NULL, identifier TEXT UNIQUE, description TEXT DEFAULT '', last_change DATETIME NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now' )), min_x DOUBLE, min_y DOUBLE, max_x DOUBLE, max_y DOUBLE, srs_id INTEGER, CONSTRAINT fk_gc_r_srs_id FOREIGN KEY (srs_id) REFERENCES gpkg_spatial_ref_sys(srs_id));
INSERT INTO "gpkg_contents" VALUES('provider','attributes','provider',NULL,'2026-11-21T13:09:27.519Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('campsite','features','campsite',NULL,'2026-11-21T13:09:27.519Z',2680000.0,1240000.0,2690000.0,1250000.0,2056);
INSERT INTO "gpkg_contents" VALUES('facility','attributes','facility',NULL,'2026-11-21T13:09:27.519Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_BASKET','attributes','T_ILI2DB_BASKET',NULL,'2026-11-21T13:09:27.519Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_DATASET','attributes','T_ILI2DB_DATASET',NULL,'2026-11-21T13:09:27.519Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_INHERITANCE','attributes','T_ILI2DB_INHERITANCE',NULL,'2026-11-21T13:09:27.519Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_SETTINGS','attributes','T_ILI2DB_SETTINGS',NULL,'2026-11-21T13:09:27.519Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_TRAFO','attributes','T_ILI2DB_TRAFO',NULL,'2026-11-21T13:09:27.519Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_MODEL','attributes','T_ILI2DB_MODEL',NULL,'2026-11-21T13:09:27.519Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_CLASSNAME','attributes','T_ILI2DB_CLASSNAME',NULL,'2026-11-21T13:09:27.519Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_ATTRNAME','attributes','T_ILI2DB_ATTRNAME',NULL,'2026-11-21T13:09:27.519Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_COLUMN_PROP','attributes','T_ILI2DB_COLUMN_PROP',NULL,'2026-11-21T13:09:27.519Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_TABLE_PROP','attributes','T_ILI2DB_TABLE_PROP',NULL,'2026-11-21T13:09:27.519Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_KEY_OBJECT','attributes','T_KEY_OBJECT',NULL,'2026-11-21T13:09:27.519Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_META_ATTRS','attributes','T_ILI2DB_META_ATTRS',NULL,'2026-11-21T13:09:27.519Z',NULL,NULL,NULL,NULL,NULL);
CREATE TABLE gpkg_data_column_constraints (  constraint_name TEXT NOT NULL,  constraint_type TEXT NOT NULL,  value TEXT,  min NUMERIC,  min_is_inclusive BOOLEAN,  max NUMERIC,  max_is_inclusive BOOLEAN,  description TEXT,  CONSTRAINT gdcc_ntv UNIQUE (constraint_name, constraint_type, value));
CREATE TABLE gpkg_data_columns (table_name TEXT NOT NULL, column_name TEXT NOT NULL,  name TEXT UNIQUE,  title TEXT,  description TEXT,  mime_type TEXT,  constraint_name TEXT,  CONSTRAINT pk_gdc PRIMARY KEY (table_name, column_name),  CONSTRAINT fk_gdc_tn FOREIGN KEY (table_name) REFERENCES gpkg_contents(table_name));
CREATE TABLE gpkg_extensions (table_name TEXT,column_name TEXT,extension_name TEXT NOT NULL,definition TEXT NOT NULL,scope TEXT NOT NULL,CONSTRAINT ge_tce UNIQUE (table_name, column_name, extension_name));
INSERT INTO "gpkg_extensions" VALUES('gpkg_data_columns','','gpkg_schema','http://www.geopackage.org/spec120/#extension_schema','read-write');
INSERT INTO "gpkg_extensions" VALUES('gpkg_data_column_constraints','','gpkg_schema','http://www.geopackage.org/spec120/#extension_schema','read-write');
CREATE TABLE gpkg_geometry_columns ( table_name TEXT NOT NULL, column_name TEXT NOT NULL, geometry_type_name TEXT NOT NULL, srs_id INTEGER NOT NULL, z TINYINT NOT NULL, m TINYINT NOT NULL, CONSTRAINT pk_geom_cols PRIMARY KEY (table_name, column_name), CONSTRAINT uk_gc_table_name UNIQUE (table_name), CONSTRAINT fk_gc_tn FOREIGN KEY (table_name) REFERENCES gpkg_contents(table_name), CONSTRAINT fk_gc_srs FOREIGN KEY (srs_id) REFERENCES gpkg_spatial_ref_sys (srs_id));
INSERT INTO "gpkg_geometry_columns" VALUES('campsite','perimeter','POLYGON',2056,0,0);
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
CREATE TABLE provider (
  T_Id INTEGER NOT NULL PRIMARY KEY
  ,T_Ili_Tid TEXT(200) NULL
  ,aname TEXT(40) NULL
);
COMMIT;
