BEGIN TRANSACTION;
CREATE TABLE T_ILI2DB_ATTRNAME (
  IliName TEXT(1024) NOT NULL
  ,SqlName TEXT(1024) NOT NULL
  ,ColOwner TEXT(1024) NOT NULL
  ,Target TEXT(1024) NULL
  ,CONSTRAINT T_ILI2DB_ATTRNAME_SqlName_ColOwner_key UNIQUE (SqlName,ColOwner)
  ,PRIMARY KEY (SqlName,ColOwner)
);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Police_Buildings.Features.ConstructionZone.gengem','gengem','constructionzone',NULL);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Police_Buildings.Features.PoliceStation.Ident','ident','policestation',NULL);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Police_Buildings.Features.Buildings.status','astatus','buildings',NULL);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Police_Buildings.Features.ConstructionZone.zone','azone','constructionzone',NULL);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Police_Buildings.Features.Buildings.geom','geom','buildings',NULL);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Police_Buildings.Features.ConstructionZone_geom.geom','geom','constructionzone_geom',NULL);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Police_Buildings.Features.ConstructionZone.genkant','genkant','constructionzone',NULL);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Police_Buildings.Features.PoliceStationGebAssoc.numberedBuilding','numberedbuilding','policestation','buildings');
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Police_Buildings.Features.ConstructionZone.geom','geom','constructionzone',NULL);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Police_Buildings.Features.ConstructionZone.Ident','ident','constructionzone',NULL);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Police_Buildings.Features.PoliceStation.pos','pos','policestation',NULL);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Police_Buildings.Features.Buildings.regnrb','regnrb','buildings',NULL);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Police_Buildings.Features.PoliceStation.code','acode','policestation',NULL);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Police_Buildings.Features.Buildings.datumb','datumb','buildings',NULL);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Police_Buildings.Features.Buildings_geom.geom','geom','buildings_geom',NULL);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Police_Buildings.Features.Buildings.id','id','buildings',NULL);
CREATE TABLE T_ILI2DB_BASKET (
  T_Id INTEGER NOT NULL PRIMARY KEY
  ,dataset INTEGER NULL
  ,topic TEXT(200) NOT NULL
  ,T_Ili_Tid TEXT(200) NULL
  ,attachmentKey TEXT(200) NOT NULL
  ,domains TEXT(1024) NULL
);
INSERT INTO "T_ILI2DB_BASKET" VALUES(3,1,'Police_Buildings.Features',NULL,'Police_Buildings_test.xtf-3','');
CREATE TABLE T_ILI2DB_CLASSNAME (
  IliName TEXT(1024) NOT NULL PRIMARY KEY
  ,SqlName TEXT(1024) NOT NULL
);
INSERT INTO "T_ILI2DB_CLASSNAME" VALUES('Police_Buildings.Features.ConstructionZone_geom','constructionzone_geom');
INSERT INTO "T_ILI2DB_CLASSNAME" VALUES('Police_Buildings.Features.PoliceStation','policestation');
INSERT INTO "T_ILI2DB_CLASSNAME" VALUES('Police_Buildings.Features.Buildings_geom','buildings_geom');
INSERT INTO "T_ILI2DB_CLASSNAME" VALUES('Police_Buildings.Features.Buildings','buildings');
INSERT INTO "T_ILI2DB_CLASSNAME" VALUES('Police_Buildings.Features.ConstructionZone','constructionzone');
INSERT INTO "T_ILI2DB_CLASSNAME" VALUES('Police_Buildings.Features.PoliceStationGebAssoc','policestationgebassoc');
CREATE TABLE T_ILI2DB_COLUMN_PROP (
  tablename TEXT(255) NOT NULL
  ,subtype TEXT(255) NULL
  ,columnname TEXT(255) NOT NULL
  ,tag TEXT(1024) NOT NULL
  ,setting TEXT(8000) NOT NULL
);
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('constructionzone',NULL,'genkant','ch.ehi.ili2db.typeKind','TEXT');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('buildings',NULL,'id','ch.ehi.ili2db.typeKind','TEXT');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('buildings',NULL,'datumb','ch.ehi.ili2db.typeKind','TEXT');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('buildings',NULL,'astatus','ch.ehi.ili2db.typeKind','TEXT');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('policestation',NULL,'ident','ch.ehi.ili2db.typeKind','NUMERIC');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('constructionzone',NULL,'gengem','ch.ehi.ili2db.typeKind','TEXT');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('buildings_geom',NULL,'geom','ch.ehi.ili2db.coordDimension','2');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('buildings_geom',NULL,'geom','ch.ehi.ili2db.c1Max','2626000.00');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('buildings_geom',NULL,'geom','ch.ehi.ili2db.c2Max','1257000.00');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('buildings_geom',NULL,'geom','ch.ehi.ili2db.geomType','LINESTRING');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('buildings_geom',NULL,'geom','ch.ehi.ili2db.c1Min','2623000.00');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('buildings_geom',NULL,'geom','ch.ehi.ili2db.c2Min','1254000.00');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('buildings_geom',NULL,'geom','ch.ehi.ili2db.typeKind','POLYLINE');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('buildings_geom',NULL,'geom','ch.ehi.ili2db.srid','2056');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('buildings',NULL,'regnrb','ch.ehi.ili2db.typeKind','TEXT');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('policestation',NULL,'pos','ch.ehi.ili2db.coordDimension','2');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('policestation',NULL,'pos','ch.ehi.ili2db.c1Max','2626000.00');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('policestation',NULL,'pos','ch.ehi.ili2db.c2Max','1257000.00');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('policestation',NULL,'pos','ch.ehi.ili2db.geomType','POINT');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('policestation',NULL,'pos','ch.ehi.ili2db.c1Min','2623000.00');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('policestation',NULL,'pos','ch.ehi.ili2db.c2Min','1254000.00');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('policestation',NULL,'pos','ch.ehi.ili2db.typeKind','COORD');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('policestation',NULL,'pos','ch.ehi.ili2db.srid','2056');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('policestation',NULL,'acode','ch.ehi.ili2db.typeKind','TEXT');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('constructionzone_geom',NULL,'geom','ch.ehi.ili2db.coordDimension','2');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('constructionzone_geom',NULL,'geom','ch.ehi.ili2db.c1Max','2626000.00');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('constructionzone_geom',NULL,'geom','ch.ehi.ili2db.c2Max','1257000.00');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('constructionzone_geom',NULL,'geom','ch.ehi.ili2db.geomType','LINESTRING');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('constructionzone_geom',NULL,'geom','ch.ehi.ili2db.c1Min','2623000.00');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('constructionzone_geom',NULL,'geom','ch.ehi.ili2db.c2Min','1254000.00');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('constructionzone_geom',NULL,'geom','ch.ehi.ili2db.typeKind','POLYLINE');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('constructionzone_geom',NULL,'geom','ch.ehi.ili2db.srid','2056');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('policestation',NULL,'numberedbuilding','ch.ehi.ili2db.foreignKey','buildings');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('buildings',NULL,'geom','ch.ehi.ili2db.coordDimension','2');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('buildings',NULL,'geom','ch.ehi.ili2db.c1Max','2626000.00');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('buildings',NULL,'geom','ch.ehi.ili2db.c2Max','1257000.00');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('buildings',NULL,'geom','ch.ehi.ili2db.geomType','POINT');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('buildings',NULL,'geom','ch.ehi.ili2db.c1Min','2623000.00');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('buildings',NULL,'geom','ch.ehi.ili2db.c2Min','1254000.00');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('buildings',NULL,'geom','ch.ehi.ili2db.typeKind','COORD');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('buildings',NULL,'geom','ch.ehi.ili2db.srid','2056');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('constructionzone',NULL,'geom','ch.ehi.ili2db.coordDimension','2');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('constructionzone',NULL,'geom','ch.ehi.ili2db.c1Max','2626000.00');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('constructionzone',NULL,'geom','ch.ehi.ili2db.c2Max','1257000.00');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('constructionzone',NULL,'geom','ch.ehi.ili2db.geomType','POINT');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('constructionzone',NULL,'geom','ch.ehi.ili2db.c1Min','2623000.00');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('constructionzone',NULL,'geom','ch.ehi.ili2db.c2Min','1254000.00');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('constructionzone',NULL,'geom','ch.ehi.ili2db.typeKind','COORD');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('constructionzone',NULL,'geom','ch.ehi.ili2db.srid','2056');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('constructionzone',NULL,'ident','ch.ehi.ili2db.typeKind','NUMERIC');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('constructionzone',NULL,'azone','ch.ehi.ili2db.typeKind','TEXT');
CREATE TABLE T_ILI2DB_DATASET (
  T_Id INTEGER NOT NULL PRIMARY KEY
  ,datasetName TEXT(200) NULL
  ,CONSTRAINT T_ILI2DB_DATASET_datasetName_key UNIQUE (datasetName)
);
INSERT INTO "T_ILI2DB_DATASET" VALUES(1,'Police_Buildings_test.xtf-1');
CREATE TABLE T_ILI2DB_INHERITANCE (
  thisClass TEXT(1024) NOT NULL PRIMARY KEY
  ,baseClass TEXT(1024) NULL
);
INSERT INTO "T_ILI2DB_INHERITANCE" VALUES('Police_Buildings.Features.ConstructionZone_geom',NULL);
INSERT INTO "T_ILI2DB_INHERITANCE" VALUES('Police_Buildings.Features.Buildings_geom',NULL);
INSERT INTO "T_ILI2DB_INHERITANCE" VALUES('Police_Buildings.Features.Buildings',NULL);
INSERT INTO "T_ILI2DB_INHERITANCE" VALUES('Police_Buildings.Features.PoliceStationGebAssoc',NULL);
INSERT INTO "T_ILI2DB_INHERITANCE" VALUES('Police_Buildings.Features.ConstructionZone',NULL);
INSERT INTO "T_ILI2DB_INHERITANCE" VALUES('Police_Buildings.Features.PoliceStation',NULL);
CREATE TABLE T_ILI2DB_META_ATTRS (
  ilielement TEXT(255) NOT NULL
  ,attr_name TEXT(1024) NOT NULL
  ,attr_value TEXT(8000) NOT NULL
);
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Police_Buildings.Features.Buildings.id','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Police_Buildings.Features.Buildings.id','ili2db.ili.attrCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Police_Buildings.Features.ConstructionZone.gengem','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Police_Buildings.Features.ConstructionZone.gengem','ili2db.ili.attrCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Police_Buildings.Features.ConstructionZone_geom.geom','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Police_Buildings.Features.ConstructionZone_geom.geom','ili2db.ili.attrCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Police_Buildings.Features.ConstructionZone.Ident','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Police_Buildings.Features.ConstructionZone.Ident','ili2db.ili.attrCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Police_Buildings.Features.PoliceStation.code','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Police_Buildings.Features.PoliceStation.code','ili2db.ili.attrCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Police_Buildings.Features.PoliceStation.Ident','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Police_Buildings.Features.PoliceStation.Ident','ili2db.ili.attrCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Police_Buildings.Features.PoliceStation.pos','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Police_Buildings.Features.PoliceStation.pos','ili2db.ili.attrCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Police_Buildings.Features.PoliceStationGebAssoc.numberedBuilding','ili2db.ili.assocCardinalityMin','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Police_Buildings.Features.PoliceStationGebAssoc.numberedBuilding','ili2db.ili.assocCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Police_Buildings.Features.PoliceStationGebAssoc.numberedBuilding','ili2db.ili.assocKind','COMPOSITE');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Police_Buildings.Features.ConstructionZone.genkant','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Police_Buildings.Features.ConstructionZone.genkant','ili2db.ili.attrCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Police_Buildings.Features.Buildings.regnrb','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Police_Buildings.Features.Buildings.regnrb','ili2db.ili.attrCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Police_Buildings.Features.Buildings.status','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Police_Buildings.Features.Buildings.status','ili2db.ili.attrCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Police_Buildings.Features.Buildings.datumb','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Police_Buildings.Features.Buildings.datumb','ili2db.ili.attrCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Police_Buildings.Features.ConstructionZone.geom','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Police_Buildings.Features.ConstructionZone.geom','ili2db.ili.attrCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Police_Buildings.Features.ConstructionZone.zone','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Police_Buildings.Features.ConstructionZone.zone','ili2db.ili.attrCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Police_Buildings.Features','ili2db.ili.topicClasses','buildings buildings_geom constructionzone constructionzone_geom policestation');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Police_Buildings.Features.Buildings_geom.geom','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Police_Buildings.Features.Buildings_geom.geom','ili2db.ili.attrCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Police_Buildings.Features.PoliceStationGebAssoc.assignedPoliceStationCode','ili2db.ili.assocCardinalityMin','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Police_Buildings.Features.PoliceStationGebAssoc.assignedPoliceStationCode','ili2db.ili.assocCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Police_Buildings.Features.PoliceStationGebAssoc.assignedPoliceStationCode','ili2db.ili.assocKind','ASSOCIATE');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Police_Buildings.Features.Buildings.geom','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Police_Buildings.Features.Buildings.geom','ili2db.ili.attrCardinalityMin','0');
CREATE TABLE T_ILI2DB_MODEL (
  filename TEXT(250) NOT NULL
  ,iliversion TEXT(3) NOT NULL
  ,modelName TEXT NOT NULL
  ,content TEXT NOT NULL
  ,importDate DATETIME NOT NULL
  ,CONSTRAINT T_ILI2DB_MODEL_modelName_iliversion_key UNIQUE (modelName,iliversion)
  ,PRIMARY KEY (modelName,iliversion)
);
INSERT INTO "T_ILI2DB_MODEL" VALUES('Police_Buildings.ili','2.3','Police_Buildings{ INTERLIS}','INTERLIS 2.3;

MODEL Police_Buildings
  AT "http://www.gis.ethz.ch"
  VERSION "2021-12-09" =

  IMPORTS UNQUALIFIED INTERLIS;

  UNIT
    Grads [gon] = 200.00 / PI [rad];
	
    DOMAIN
      LocCoord = COORD 2623000.00 .. 2626000.00,
                       1254000.00 .. 1257000.00,
                       ROTATION 2 -> 1;
	  TextOri = 0.0 .. 399.9 [gon];

    TOPIC Features =

      CLASS ConstructionZone_geom =
        geom : POLYLINE WITH (STRAIGHTS) VERTEX LocCoord WITHOUT OVERLAPS > 0.05;
      END ConstructionZone_geom;
      
      CLASS ConstructionZone =
        Ident: 1..9999;
        geom : LocCoord;
        zone : TEXT*30;
        gengem : TEXT*8;
        genkant : TEXT*8;
      UNIQUE Ident;
	  END ConstructionZone;

      CLASS Buildings_geom =
        geom : POLYLINE WITH (STRAIGHTS) VERTEX LocCoord WITHOUT OVERLAPS > 0.00;
      END Buildings_geom;
      
      CLASS Buildings =
        geom : LocCoord;
        id : TEXT*10;
        regnrb : TEXT*9;
        datumb : TEXT*8;
        status : TEXT*15;
      UNIQUE id;
      END Buildings;

      CLASS PoliceStation =
	    Ident: 1..9999;
	    pos: LocCoord;
	    code: TEXT*4;
	  UNIQUE Ident;
	  END PoliceStation;

	  ASSOCIATION PoliceStationGebAssoc =
	    numberedBuilding -<#> {1} Buildings;
	    assignedPoliceStationCode -- {1} PoliceStation;
	  END PoliceStationGebAssoc;

    END Features;

  END Police_Buildings.
',1795262969985);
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
INSERT INTO "T_ILI2DB_TABLE_PROP" VALUES('buildings_geom','ch.ehi.ili2db.tableKind','CLASS');
INSERT INTO "T_ILI2DB_TABLE_PROP" VALUES('buildings','ch.ehi.ili2db.tableKind','CLASS');
INSERT INTO "T_ILI2DB_TABLE_PROP" VALUES('constructionzone','ch.ehi.ili2db.tableKind','CLASS');
INSERT INTO "T_ILI2DB_TABLE_PROP" VALUES('policestation','ch.ehi.ili2db.tableKind','CLASS');
INSERT INTO "T_ILI2DB_TABLE_PROP" VALUES('constructionzone_geom','ch.ehi.ili2db.tableKind','CLASS');
CREATE TABLE T_ILI2DB_TRAFO (
  iliname TEXT(1024) NOT NULL
  ,tag TEXT(1024) NOT NULL
  ,setting TEXT(1024) NOT NULL
);
INSERT INTO "T_ILI2DB_TRAFO" VALUES('Police_Buildings.Features.ConstructionZone_geom','ch.ehi.ili2db.inheritance','newClass');
INSERT INTO "T_ILI2DB_TRAFO" VALUES('Police_Buildings.Features.PoliceStation','ch.ehi.ili2db.inheritance','newClass');
INSERT INTO "T_ILI2DB_TRAFO" VALUES('Police_Buildings.Features.Buildings_geom','ch.ehi.ili2db.inheritance','newClass');
INSERT INTO "T_ILI2DB_TRAFO" VALUES('Police_Buildings.Features.Buildings','ch.ehi.ili2db.inheritance','newClass');
INSERT INTO "T_ILI2DB_TRAFO" VALUES('Police_Buildings.Features.ConstructionZone','ch.ehi.ili2db.inheritance','newClass');
INSERT INTO "T_ILI2DB_TRAFO" VALUES('Police_Buildings.Features.PoliceStationGebAssoc','ch.ehi.ili2db.inheritance','embedded');
CREATE TABLE T_KEY_OBJECT (
  T_Key TEXT(30) NOT NULL PRIMARY KEY
  ,T_LastUniqueId INTEGER NOT NULL
  ,T_LastChange DATETIME NOT NULL
  ,T_CreateDate DATETIME NOT NULL
  ,T_User TEXT(40) NOT NULL
);
INSERT INTO "T_KEY_OBJECT" VALUES('T_Id',42,1795262971297,1795262971211,'');
CREATE TABLE buildings (
  T_Id INTEGER NOT NULL PRIMARY KEY
  ,T_basket INTEGER NOT NULL
  ,T_Ili_Tid TEXT(200) NULL
  ,geom POINT NULL
  ,id TEXT(10) NULL
  ,regnrb TEXT(9) NULL
  ,datumb TEXT(8) NULL
  ,astatus TEXT(15) NULL
);
INSERT INTO "buildings" VALUES(15,3,'b1',X'475000020000080841440538400000004144053840000000413326C500000000413326C50000000000000000014144053840000000413326C500000000','B-0001','BG19-0142','20190312','gueltig');
INSERT INTO "buildings" VALUES(16,3,'b2',X'475000020000080841440543800000004144054380000000413326C500000000413326C50000000000000000014144054380000000413326C500000000','B-0002','BG19-0143','20190312','gueltig');
INSERT INTO "buildings" VALUES(17,3,'b3',X'47500002000008084144053580000000414405358000000041332702000000004133270200000000000000000141440535800000004133270200000000','B-0003','BG07-0031','20070621','gueltig');
INSERT INTO "buildings" VALUES(18,3,'b4',X'475000020000080841440567000000004144056700000000413326D000000000413326D00000000000000000014144056700000000413326D000000000','B-0004','BG98-0007','19980904','gueltig');
INSERT INTO "buildings" VALUES(19,3,'b5',X'47500002000008084144056980000000414405698000000041332701000000004133270100000000000000000141440569800000004133270100000000','B-0005','BG26-0311','20260815','projektiert');
INSERT INTO "buildings" VALUES(20,3,'b6',X'47500002000008084144058C000000004144058C00000000413326C700000000413326C70000000000000000014144058C00000000413326C700000000','B-0006','BG11-0256','20111103','gueltig');
CREATE TABLE buildings_geom (
  T_Id INTEGER NOT NULL PRIMARY KEY
  ,T_basket INTEGER NOT NULL
  ,T_Ili_Tid TEXT(200) NULL
  ,geom LINESTRING NULL
);
INSERT INTO "buildings_geom" VALUES(8,3,'bg1',X'475000020000080841440532000000004144053E80000000413326BC00000000413326CE000000000000000002000000054144053200000000413326BC000000004144053E80000000413326BC000000004144053E80000000413326CE000000004144053200000000413326CE000000004144053200000000413326BC00000000');
INSERT INTO "buildings_geom" VALUES(9,3,'bg2',X'47500002000008084144053E800000004144054880000000413326BC00000000413326CE000000000000000002000000044144053E80000000413326BC000000004144054880000000413326BC000000004144054880000000413326CE000000004144053E80000000413326CE00000000');
INSERT INTO "buildings_geom" VALUES(10,3,'bg3',X'475000020000080841440532000000004144054600000000413326EE0000000041332711000000000000000002000000074144053200000000413326EE000000004144054600000000413326EE000000004144054600000000413326FA000000004144053900000000413326FA0000000041440539000000004133271100000000414405320000000041332711000000004144053200000000413326EE00000000');
INSERT INTO "buildings_geom" VALUES(11,3,'bg4',X'475000020000080841440564000000004144057800000000413326BC00000000413326E4000000000000000002000000054144056400000000413326BC000000004144057800000000413326BC000000004144057800000000413326E4000000004144056400000000413326E4000000004144056400000000413326BC00000000');
INSERT INTO "buildings_geom" VALUES(12,3,'bg5',X'47500002000008084144056A000000004144057200000000413326C800000000413326D8000000000000000002000000054144056A00000000413326C8000000004144057200000000413326C8000000004144057200000000413326D8000000004144056A00000000413326D8000000004144056A00000000413326C800000000');
INSERT INTO "buildings_geom" VALUES(13,3,'bg6',X'475000020000080841440564000000004144056F00000000413326F8000000004133270A000000000000000002000000054144056400000000413326F8000000004144056F00000000413326F8000000004144056F000000004133270A0000000041440564000000004133270A000000004144056400000000413326F800000000');
INSERT INTO "buildings_geom" VALUES(14,3,'bg7',X'475000020000080841440582000000004144059600000000413326BC00000000413326D2000000000000000002000000054144058200000000413326BC000000004144059600000000413326BC000000004144059600000000413326D2000000004144058200000000413326D2000000004144058200000000413326BC00000000');
CREATE TABLE constructionzone (
  T_Id INTEGER NOT NULL PRIMARY KEY
  ,T_basket INTEGER NOT NULL
  ,T_Ili_Tid TEXT(200) NULL
  ,ident INTEGER NULL
  ,geom POINT NULL
  ,azone TEXT(30) NULL
  ,gengem TEXT(8) NULL
  ,genkant TEXT(8) NULL
);
INSERT INTO "constructionzone" VALUES(6,3,'z1',1,X'47500002000008084144052D000000004144052D00000000413326B200000000413326B20000000000000000014144052D00000000413326B200000000','W2 Wohnzone','20180501','20181115');
INSERT INTO "constructionzone" VALUES(7,3,'z2',2,X'47500002000008084144059B000000004144059B000000004133271600000000413327160000000000000000014144059B000000004133271600000000','Sport_Erholung','20180501','20181115');
CREATE TABLE constructionzone_geom (
  T_Id INTEGER NOT NULL PRIMARY KEY
  ,T_basket INTEGER NOT NULL
  ,T_Ili_Tid TEXT(200) NULL
  ,geom LINESTRING NULL
);
INSERT INTO "constructionzone_geom" VALUES(4,3,'zg1',X'475000020000080841440528000000004144055500000000413326A80000000041332720000000000000000002000000054144052800000000413326A8000000004144055500000000413326A80000000041440555000000004133272000000000414405280000000041332720000000004144052800000000413326A800000000');
INSERT INTO "constructionzone_geom" VALUES(5,3,'zg2',X'47500002000008084144055500000000414405A000000000413326A80000000041332720000000000000000002000000044144055500000000413326A800000000414405A000000000413326A800000000414405A000000000413327200000000041440555000000004133272000000000');
CREATE TABLE gpkg_contents ( table_name TEXT NOT NULL PRIMARY KEY, data_type TEXT NOT NULL, identifier TEXT UNIQUE, description TEXT DEFAULT '', last_change DATETIME NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now' )), min_x DOUBLE, min_y DOUBLE, max_x DOUBLE, max_y DOUBLE, srs_id INTEGER, CONSTRAINT fk_gc_r_srs_id FOREIGN KEY (srs_id) REFERENCES gpkg_spatial_ref_sys(srs_id));
INSERT INTO "gpkg_contents" VALUES('constructionzone_geom','features','constructionzone_geom',NULL,'2026-11-21T13:09:29.951Z',2623000.0,1254000.0,2626000.0,1257000.0,2056);
INSERT INTO "gpkg_contents" VALUES('constructionzone','features','constructionzone',NULL,'2026-11-21T13:09:29.951Z',2623000.0,1254000.0,2626000.0,1257000.0,2056);
INSERT INTO "gpkg_contents" VALUES('buildings_geom','features','buildings_geom',NULL,'2026-11-21T13:09:29.951Z',2623000.0,1254000.0,2626000.0,1257000.0,2056);
INSERT INTO "gpkg_contents" VALUES('buildings','features','buildings',NULL,'2026-11-21T13:09:29.951Z',2623000.0,1254000.0,2626000.0,1257000.0,2056);
INSERT INTO "gpkg_contents" VALUES('policestation','features','policestation',NULL,'2026-11-21T13:09:29.951Z',2623000.0,1254000.0,2626000.0,1257000.0,2056);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_BASKET','attributes','T_ILI2DB_BASKET',NULL,'2026-11-21T13:09:29.951Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_DATASET','attributes','T_ILI2DB_DATASET',NULL,'2026-11-21T13:09:29.951Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_INHERITANCE','attributes','T_ILI2DB_INHERITANCE',NULL,'2026-11-21T13:09:29.951Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_SETTINGS','attributes','T_ILI2DB_SETTINGS',NULL,'2026-11-21T13:09:29.951Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_TRAFO','attributes','T_ILI2DB_TRAFO',NULL,'2026-11-21T13:09:29.951Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_MODEL','attributes','T_ILI2DB_MODEL',NULL,'2026-11-21T13:09:29.951Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_CLASSNAME','attributes','T_ILI2DB_CLASSNAME',NULL,'2026-11-21T13:09:29.951Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_ATTRNAME','attributes','T_ILI2DB_ATTRNAME',NULL,'2026-11-21T13:09:29.951Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_COLUMN_PROP','attributes','T_ILI2DB_COLUMN_PROP',NULL,'2026-11-21T13:09:29.951Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_TABLE_PROP','attributes','T_ILI2DB_TABLE_PROP',NULL,'2026-11-21T13:09:29.951Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_KEY_OBJECT','attributes','T_KEY_OBJECT',NULL,'2026-11-21T13:09:29.951Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_META_ATTRS','attributes','T_ILI2DB_META_ATTRS',NULL,'2026-11-21T13:09:29.951Z',NULL,NULL,NULL,NULL,NULL);
CREATE TABLE gpkg_data_column_constraints (  constraint_name TEXT NOT NULL,  constraint_type TEXT NOT NULL,  value TEXT,  min NUMERIC,  min_is_inclusive BOOLEAN,  max NUMERIC,  max_is_inclusive BOOLEAN,  description TEXT,  CONSTRAINT gdcc_ntv UNIQUE (constraint_name, constraint_type, value));
CREATE TABLE gpkg_data_columns (table_name TEXT NOT NULL, column_name TEXT NOT NULL,  name TEXT UNIQUE,  title TEXT,  description TEXT,  mime_type TEXT,  constraint_name TEXT,  CONSTRAINT pk_gdc PRIMARY KEY (table_name, column_name),  CONSTRAINT fk_gdc_tn FOREIGN KEY (table_name) REFERENCES gpkg_contents(table_name));
CREATE TABLE gpkg_extensions (table_name TEXT,column_name TEXT,extension_name TEXT NOT NULL,definition TEXT NOT NULL,scope TEXT NOT NULL,CONSTRAINT ge_tce UNIQUE (table_name, column_name, extension_name));
INSERT INTO "gpkg_extensions" VALUES('gpkg_data_columns','','gpkg_schema','http://www.geopackage.org/spec120/#extension_schema','read-write');
INSERT INTO "gpkg_extensions" VALUES('gpkg_data_column_constraints','','gpkg_schema','http://www.geopackage.org/spec120/#extension_schema','read-write');
CREATE TABLE gpkg_geometry_columns ( table_name TEXT NOT NULL, column_name TEXT NOT NULL, geometry_type_name TEXT NOT NULL, srs_id INTEGER NOT NULL, z TINYINT NOT NULL, m TINYINT NOT NULL, CONSTRAINT pk_geom_cols PRIMARY KEY (table_name, column_name), CONSTRAINT uk_gc_table_name UNIQUE (table_name), CONSTRAINT fk_gc_tn FOREIGN KEY (table_name) REFERENCES gpkg_contents(table_name), CONSTRAINT fk_gc_srs FOREIGN KEY (srs_id) REFERENCES gpkg_spatial_ref_sys (srs_id));
INSERT INTO "gpkg_geometry_columns" VALUES('constructionzone_geom','geom','LINESTRING',2056,0,0);
INSERT INTO "gpkg_geometry_columns" VALUES('constructionzone','geom','POINT',2056,0,0);
INSERT INTO "gpkg_geometry_columns" VALUES('buildings_geom','geom','LINESTRING',2056,0,0);
INSERT INTO "gpkg_geometry_columns" VALUES('buildings','geom','POINT',2056,0,0);
INSERT INTO "gpkg_geometry_columns" VALUES('policestation','pos','POINT',2056,0,0);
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
CREATE TABLE policestation (
  T_Id INTEGER NOT NULL PRIMARY KEY
  ,T_basket INTEGER NOT NULL
  ,T_Ili_Tid TEXT(200) NULL
  ,ident INTEGER NULL
  ,pos POINT NULL
  ,acode TEXT(4) NULL
  ,numberedbuilding INTEGER NULL
);
INSERT INTO "policestation" VALUES(21,3,'p1',1,X'475000020000080841440538400000004144053840000000413326BA00000000413326BA0000000000000000014144053840000000413326BA00000000','12',15);
INSERT INTO "policestation" VALUES(22,3,'p2',2,X'475000020000080841440543800000004144054380000000413326BA00000000413326BA0000000000000000014144054380000000413326BA00000000','14',16);
INSERT INTO "policestation" VALUES(24,3,'p3',3,X'47500002000008084144053C000000004144053C00000000413326EC00000000413326EC0000000000000000014144053C00000000413326EC00000000','3',17);
INSERT INTO "policestation" VALUES(25,3,'p4',4,X'475000020000080841440563000000004144056300000000413326C600000000413326C60000000000000000014144056300000000413326C600000000','7',18);
INSERT INTO "policestation" VALUES(26,3,'p5',5,X'475000020000080841440569800000004144056980000000413326F600000000413326F60000000000000000014144056980000000413326F600000000','16',19);
INSERT INTO "policestation" VALUES(27,3,'p6',6,X'475000020000080841440591000000004144059100000000413326BA00000000413326BA0000000000000000014144059100000000413326BA00000000','21a',20);
COMMIT;
