BEGIN TRANSACTION;
CREATE TABLE T_ILI2DB_ATTRNAME (
  IliName TEXT(1024) NOT NULL
  ,SqlName TEXT(1024) NOT NULL
  ,ColOwner TEXT(1024) NOT NULL
  ,Target TEXT(1024) NULL
  ,CONSTRAINT T_ILI2DB_ATTRNAME_ColOwner_SqlName_key UNIQUE (ColOwner,SqlName)
  ,PRIMARY KEY (ColOwner,SqlName)
);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Cultural_Heritage_Points.Heritage.HeritagePoint.Municipality','municipality','heritagepoint',NULL);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Cultural_Heritage_Points.Heritage.HeritagePoint.Canton','canton','heritagepoint',NULL);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Cultural_Heritage_Points.Heritage.HeritagePoint.Significance','significance','heritagepoint',NULL);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Cultural_Heritage_Points.Heritage.HeritagePoint.Source','asource','heritagepoint',NULL);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Cultural_Heritage_Points.Heritage.HeritagePoint.SourceId','sourceid','heritagepoint',NULL);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Cultural_Heritage_Points.Heritage.HeritagePoint.Description','adescription','heritagepoint',NULL);
INSERT INTO "T_ILI2DB_ATTRNAME" VALUES('Cultural_Heritage_Points.Heritage.HeritagePoint.Position','aposition','heritagepoint',NULL);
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
INSERT INTO "T_ILI2DB_CLASSNAME" VALUES('Cultural_Heritage_Points.Heritage.HeritagePoint','heritagepoint');
CREATE TABLE T_ILI2DB_COLUMN_PROP (
  tablename TEXT(255) NOT NULL
  ,subtype TEXT(255) NULL
  ,columnname TEXT(255) NOT NULL
  ,tag TEXT(1024) NOT NULL
  ,setting TEXT(8000) NOT NULL
);
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('heritagepoint',NULL,'canton','ch.ehi.ili2db.typeKind','ENUM');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('heritagepoint',NULL,'aposition','ch.ehi.ili2db.coordDimension','2');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('heritagepoint',NULL,'aposition','ch.ehi.ili2db.c1Max','2870000.000');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('heritagepoint',NULL,'aposition','ch.ehi.ili2db.c2Max','1310000.000');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('heritagepoint',NULL,'aposition','ch.ehi.ili2db.geomType','POINT');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('heritagepoint',NULL,'aposition','ch.ehi.ili2db.c1Min','2460000.000');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('heritagepoint',NULL,'aposition','ch.ehi.ili2db.c2Min','1045000.000');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('heritagepoint',NULL,'aposition','ch.ehi.ili2db.typeKind','COORD');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('heritagepoint',NULL,'aposition','ch.ehi.ili2db.srid','2056');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('heritagepoint','heritagepoint','canton','ch.ehi.ili2db.enumDomain','CHAdminCodes_V1.CHCantonCode');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('heritagepoint',NULL,'sourceid','ch.ehi.ili2db.typeKind','TEXT');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('heritagepoint',NULL,'asource','ch.ehi.ili2db.typeKind','ENUM');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('heritagepoint',NULL,'municipality','ch.ehi.ili2db.typeKind','TEXT');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('heritagepoint',NULL,'significance','ch.ehi.ili2db.typeKind','ENUM');
INSERT INTO "T_ILI2DB_COLUMN_PROP" VALUES('heritagepoint',NULL,'adescription','ch.ehi.ili2db.typeKind','TEXT');
CREATE TABLE T_ILI2DB_DATASET (
  T_Id INTEGER NOT NULL PRIMARY KEY
  ,datasetName TEXT(200) NULL
  ,CONSTRAINT T_ILI2DB_DATASET_datasetName_key UNIQUE (datasetName)
);
CREATE TABLE T_ILI2DB_INHERITANCE (
  thisClass TEXT(1024) NOT NULL PRIMARY KEY
  ,baseClass TEXT(1024) NULL
);
INSERT INTO "T_ILI2DB_INHERITANCE" VALUES('Cultural_Heritage_Points.Heritage.HeritagePoint',NULL);
CREATE TABLE T_ILI2DB_META_ATTRS (
  ilielement TEXT(255) NOT NULL
  ,attr_name TEXT(1024) NOT NULL
  ,attr_value TEXT(8000) NOT NULL
);
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Cultural_Heritage_Points.Heritage.HeritagePoint.Canton','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Cultural_Heritage_Points.Heritage.HeritagePoint.Canton','ili2db.ili.attrCardinalityMin','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('DictionariesCH_V1','furtherInformation','http://www.geo.admin.ch/internet/geoportal/de/home/topics/geobasedata/models.html');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('DictionariesCH_V1','ili2db.ili.lang','en');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('DictionariesCH_V1','technicalContact','mailto:models@geo.admin.ch');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Cultural_Heritage_Points.Heritage.HeritagePoint.Source','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Cultural_Heritage_Points.Heritage.HeritagePoint.Source','ili2db.ili.attrCardinalityMin','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHAgencies.Agency.Name','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHAgencies.Agency.Name','ili2db.ili.attrCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHMunicipalities.Hierarchy.UpperLevelUnit','ili2db.ili.assocCardinalityMin','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHMunicipalities.Hierarchy.UpperLevelUnit','ili2db.ili.assocCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHMunicipalities.Hierarchy.UpperLevelUnit','ili2db.ili.assocKind','AGGREGATE');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnits_V1','furtherInformation','https://www.geo.admin.ch/internet/geoportal/de/home/topics/geobasedata/models.html');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnits_V1','ili2db.ili.lang','en');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnits_V1','technicalContact','mailto:models@geo.admin.ch');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnits_V1.AdministrativeUnits.UnionMembers.Union','ili2db.ili.assocCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnits_V1.AdministrativeUnits.UnionMembers.Union','ili2db.ili.assocCardinalityMax','*');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnits_V1.AdministrativeUnits.UnionMembers.Union','ili2db.ili.assocKind','AGGREGATE');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Cultural_Heritage_Points.Heritage.HeritagePoint.SourceId','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Cultural_Heritage_Points.Heritage.HeritagePoint.SourceId','ili2db.ili.attrCardinalityMin','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHDistricts.CHDistrict.ShortName','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHDistricts.CHDistrict.ShortName','ili2db.ili.attrCardinalityMin','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Cultural_Heritage_Points.Heritage.HeritagePoint.Significance','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Cultural_Heritage_Points.Heritage.HeritagePoint.Significance','ili2db.ili.attrCardinalityMin','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnits_V1.CountryNames.CountryName.Code','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnits_V1.CountryNames.CountryName.Code','ili2db.ili.attrCardinalityMin','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Cultural_Heritage_Points.Heritage.HeritagePoint.Municipality','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Cultural_Heritage_Points.Heritage.HeritagePoint.Municipality','ili2db.ili.attrCardinalityMin','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnits_V1.AdministrativeUnits','ili2db.ili.topicClasses','administrativeunion administrativeunit unionmembers');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHCantons.CHCanton.Code','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHCantons.CHCanton.Code','ili2db.ili.attrCardinalityMin','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHAdministrativeUnions.AdministrativeUnion.Description','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHAdministrativeUnions.AdministrativeUnion.Description','ili2db.ili.attrCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHDistricts.Hierarchy.UpperLevelUnit','ili2db.ili.assocCardinalityMin','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHDistricts.Hierarchy.UpperLevelUnit','ili2db.ili.assocCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHDistricts.Hierarchy.UpperLevelUnit','ili2db.ili.assocKind','AGGREGATE');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHMunicipalities','ili2db.ili.topicClasses','administrativeunion administrativeunit chmunicipality unionmembers');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Dictionaries_V1.Dictionaries','ili2db.ili.topicClasses','dictionary');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHDistricts.Hierarchy.LowerLevelUnit','ili2db.ili.assocCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHDistricts.Hierarchy.LowerLevelUnit','ili2db.ili.assocCardinalityMax','*');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHDistricts.Hierarchy.LowerLevelUnit','ili2db.ili.assocKind','ASSOCIATE');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Dictionaries_V1','furtherInformation','http://www.geo.admin.ch/internet/geoportal/de/home/topics/geobasedata/models.html');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Dictionaries_V1','ili2db.ili.lang','en');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Dictionaries_V1','technicalContact','mailto:models@geo.admin.ch');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHCantons.CHCanton.Name','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHCantons.CHCanton.Name','ili2db.ili.attrCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHCantons.Hierarchy.LowerLevelUnit','ili2db.ili.assocCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHCantons.Hierarchy.LowerLevelUnit','ili2db.ili.assocCardinalityMax','*');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHCantons.Hierarchy.LowerLevelUnit','ili2db.ili.assocKind','ASSOCIATE');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHMunicipalities.CHMunicipality.Name','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHMunicipalities.CHMunicipality.Name','ili2db.ili.attrCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Cultural_Heritage_Points.Heritage.HeritagePoint.Description','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Cultural_Heritage_Points.Heritage.HeritagePoint.Description','ili2db.ili.attrCardinalityMin','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Cultural_Heritage_Points','ili2db.ili.lang','en');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHCantons.Hierarchy.UpperLevelUnit','ili2db.ili.assocCardinalityMin','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHCantons.Hierarchy.UpperLevelUnit','ili2db.ili.assocCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHCantons.Hierarchy.UpperLevelUnit','ili2db.ili.assocKind','AGGREGATE');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Dictionaries_V1.Dictionaries.Dictionary.Entries','ili2db.ili.attrCardinalityMax','*');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Dictionaries_V1.Dictionaries.Dictionary.Entries','ili2db.ili.attrCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnits_V1.AdministrativeUnits.Hierarchy.UpperLevelUnit','ili2db.ili.assocCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnits_V1.AdministrativeUnits.Hierarchy.UpperLevelUnit','ili2db.ili.assocCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnits_V1.AdministrativeUnits.Hierarchy.UpperLevelUnit','ili2db.ili.assocKind','AGGREGATE');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Cultural_Heritage_Points.Heritage.HeritagePoint.Position','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Cultural_Heritage_Points.Heritage.HeritagePoint.Position','ili2db.ili.attrCardinalityMin','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHAgencies.Agency.Web','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHAgencies.Agency.Web','ili2db.ili.attrCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnits_V1.Agencies.Organisation.Orderer','ili2db.ili.assocCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnits_V1.Agencies.Organisation.Orderer','ili2db.ili.assocCardinalityMax','*');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnits_V1.Agencies.Organisation.Orderer','ili2db.ili.assocKind','ASSOCIATE');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHMunicipalities.Hierarchy.LowerLevelUnit','ili2db.ili.assocCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHMunicipalities.Hierarchy.LowerLevelUnit','ili2db.ili.assocCardinalityMax','*');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHMunicipalities.Hierarchy.LowerLevelUnit','ili2db.ili.assocKind','ASSOCIATE');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnits_V1.AdministrativeUnits.Hierarchy.LowerLevelUnit','ili2db.ili.assocCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnits_V1.AdministrativeUnits.Hierarchy.LowerLevelUnit','ili2db.ili.assocCardinalityMax','*');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnits_V1.AdministrativeUnits.Hierarchy.LowerLevelUnit','ili2db.ili.assocKind','ASSOCIATE');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHMunicipalities.CHMunicipality.Web','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHMunicipalities.CHMunicipality.Web','ili2db.ili.attrCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('DictionariesCH_V1.Dictionaries','ili2db.ili.topicClasses','dictionrsch_v1dictionaries_dictionary');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1','furtherInformation','https://www.geo.admin.ch/de/geoinformation-schweiz/geobasisdaten/geodata-models.html');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1','ili2db.ili.lang','en');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1','technicalContact','mailto:models@geo.admin.ch');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHMunicipalities.CHMunicipality.Code','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHMunicipalities.CHMunicipality.Code','ili2db.ili.attrCardinalityMin','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHAdministrativeUnions.AdministrativeUnion.Web','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHAdministrativeUnions.AdministrativeUnion.Web','ili2db.ili.attrCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Dictionaries_V1.Dictionaries.Entry.Text','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Dictionaries_V1.Dictionaries.Entry.Text','ili2db.ili.attrCardinalityMin','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnits_V1.Countries.Country.Code','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnits_V1.Countries.Country.Code','ili2db.ili.attrCardinalityMin','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHAdministrativeUnions','ili2db.ili.topicClasses','administrativeunit admnstrtsch_v1chadministrtvnons_administrativeunion unionmembers');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHCantons.CHCanton.Web','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHCantons.CHCanton.Web','ili2db.ili.attrCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHAdministrativeUnions.AdministrativeUnion.Name','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHAdministrativeUnions.AdministrativeUnion.Name','ili2db.ili.attrCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Cultural_Heritage_Points.Heritage','ili2db.ili.topicClasses','heritagepoint');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHAgencies.Agency.Description','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHAgencies.Agency.Description','ili2db.ili.attrCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnits_V1.Agencies','ili2db.ili.topicClasses','organisation');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnits_V1.CountryNames','ili2db.ili.topicClasses','countrynamestranslation dictionary');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnits_V1.AdministrativeUnits.UnionMembers.Member','ili2db.ili.assocCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnits_V1.AdministrativeUnits.UnionMembers.Member','ili2db.ili.assocCardinalityMax','*');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnits_V1.AdministrativeUnits.UnionMembers.Member','ili2db.ili.assocKind','ASSOCIATE');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHCantons','ili2db.ili.topicClasses','administrativeunion administrativeunit chcanton unionmembers');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHAgencies','ili2db.ili.topicClasses','agency organisation');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnits_V1.Countries','ili2db.ili.topicClasses','administrativeunion administrativeunit country unionmembers');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Dictionaries_V1.Dictionaries.Dictionary.Language','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('Dictionaries_V1.Dictionaries.Dictionary.Language','ili2db.ili.attrCardinalityMin','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHDistricts.CHDistrict.Name','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHDistricts.CHDistrict.Name','ili2db.ili.attrCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnits_V1.Agencies.Authority.Agency','ili2db.ili.assocCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnits_V1.Agencies.Authority.Agency','ili2db.ili.assocCardinalityMax','*');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnits_V1.Agencies.Authority.Agency','ili2db.ili.assocKind','ASSOCIATE');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnits_V1.Agencies.Organisation.Executor','ili2db.ili.assocCardinalityMin','0');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnits_V1.Agencies.Organisation.Executor','ili2db.ili.assocCardinalityMax','*');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnits_V1.Agencies.Organisation.Executor','ili2db.ili.assocKind','ASSOCIATE');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnits_V1.Agencies.Authority.Supervisor','ili2db.ili.assocCardinalityMin','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnits_V1.Agencies.Authority.Supervisor','ili2db.ili.assocCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnits_V1.Agencies.Authority.Supervisor','ili2db.ili.assocKind','AGGREGATE');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHDistricts','ili2db.ili.topicClasses','administrativeunion administrativeunit chdistrict unionmembers');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHDistricts.CHDistrict.Web','ili2db.ili.attrCardinalityMax','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnitsCH_V1.CHDistricts.CHDistrict.Web','ili2db.ili.attrCardinalityMin','1');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnits_V1.CountryNames.CountryNamesTranslation.Entries','ili2db.ili.attrCardinalityMax','*');
INSERT INTO "T_ILI2DB_META_ATTRS" VALUES('AdministrativeUnits_V1.CountryNames.CountryNamesTranslation.Entries','ili2db.ili.attrCardinalityMin','0');
CREATE TABLE T_ILI2DB_MODEL (
  filename TEXT(250) NOT NULL
  ,iliversion TEXT(3) NOT NULL
  ,modelName TEXT NOT NULL
  ,content TEXT NOT NULL
  ,importDate DATETIME NOT NULL
  ,CONSTRAINT T_ILI2DB_MODEL_iliversion_modelName_key UNIQUE (iliversion,modelName)
  ,PRIMARY KEY (iliversion,modelName)
);
INSERT INTO "T_ILI2DB_MODEL" VALUES('CoordSys.ili','2.3','CoordSys','!! File CoordSys.ili Release 2026-02-25

INTERLIS 2.3;

!! 2026-02-25 Range of Angle_DMS_S.Degree adapted to INTERLIS Standard
!! 2015-11-24 Cardinalities adapted (line 122, 123, 124, 132, 133, 134, 142, 143,
!!                                   148, 149, 163, 164, 168, 169, 206 and 207)
!!@precursorVersion = 2015-11-24

REFSYSTEM MODEL CoordSys (en) AT "http://www.interlis.ch/models"
  VERSION "2026-02-25" =

  UNIT
    Angle_Degree = 180 / PI [INTERLIS.rad];
    Angle_Minute = 1 / 60 [Angle_Degree];
    Angle_Second = 1 / 60 [Angle_Minute];

  STRUCTURE Angle_DMS_S =
    Degrees: -179 .. 180 CIRCULAR [Angle_Degree];
    CONTINUOUS SUBDIVISION Minutes: 0 .. 59 CIRCULAR [Angle_Minute];
    CONTINUOUS SUBDIVISION Seconds: 0.000 .. 59.999 CIRCULAR [Angle_Second];
  END Angle_DMS_S;

  DOMAIN
    Angle_DMS = FORMAT BASED ON Angle_DMS_S (Degrees ":" Minutes ":" Seconds);
    Angle_DMS_90 EXTENDS Angle_DMS = "-90:00:00.000" .. "90:00:00.000";


  TOPIC CoordsysTopic =

    !! Special space aspects to be referenced
    !! **************************************

    CLASS Ellipsoid EXTENDS INTERLIS.REFSYSTEM =
      EllipsoidAlias: TEXT*70;
      SemiMajorAxis: MANDATORY 6360000.0000 .. 6390000.0000 [INTERLIS.m];
      InverseFlattening: MANDATORY 0.00000000 .. 350.00000000;
      !! The inverse flattening 0 characterizes the 2-dim sphere
      Remarks: TEXT*70;
    END Ellipsoid;

    CLASS GravityModel EXTENDS INTERLIS.REFSYSTEM =
      GravityModAlias: TEXT*70;
      Definition: TEXT*70;
    END GravityModel;

    CLASS GeoidModel EXTENDS INTERLIS.REFSYSTEM =
      GeoidModAlias: TEXT*70;
      Definition: TEXT*70;
    END GeoidModel;


    !! Coordinate systems for geodetic purposes
    !! ****************************************

    STRUCTURE LengthAXIS EXTENDS INTERLIS.AXIS =
      ShortName: TEXT*12;
      Description: TEXT*255;
    PARAMETER
      Unit (EXTENDED): NUMERIC [INTERLIS.LENGTH];
    END LengthAXIS;

    STRUCTURE AngleAXIS EXTENDS INTERLIS.AXIS =
      ShortName: TEXT*12;
      Description: TEXT*255;
    PARAMETER
      Unit (EXTENDED): NUMERIC [INTERLIS.ANGLE];
    END AngleAXIS;

    CLASS GeoCartesian1D EXTENDS INTERLIS.COORDSYSTEM =
      Axis (EXTENDED): LIST {1} OF LengthAXIS;
    END GeoCartesian1D;

    CLASS GeoHeight EXTENDS GeoCartesian1D =
      System: MANDATORY (
        normal,
        orthometric,
        ellipsoidal,
        other);
      ReferenceHeight: MANDATORY -10000.000 .. +10000.000 [INTERLIS.m];
      ReferenceHeightDescr: TEXT*70;
    END GeoHeight;

    ASSOCIATION HeightEllips =
      GeoHeightRef -- {*} GeoHeight;
      EllipsoidRef -- {1} Ellipsoid;
    END HeightEllips;

    ASSOCIATION HeightGravit =
      GeoHeightRef -- {*} GeoHeight;
      GravityRef -- {1} GravityModel;
    END HeightGravit;

    ASSOCIATION HeightGeoid =
      GeoHeightRef -- {*} GeoHeight;
      GeoidRef -- {1} GeoidModel;
    END HeightGeoid;

    CLASS GeoCartesian2D EXTENDS INTERLIS.COORDSYSTEM =
      Definition: TEXT*70;
      Axis (EXTENDED): LIST {2} OF LengthAXIS;
    END GeoCartesian2D;

    CLASS GeoCartesian3D EXTENDS INTERLIS.COORDSYSTEM =
      Definition: TEXT*70;
      Axis (EXTENDED): LIST {3} OF LengthAXIS;
    END GeoCartesian3D;

    CLASS GeoEllipsoidal EXTENDS INTERLIS.COORDSYSTEM =
      Definition: TEXT*70;
      Axis (EXTENDED): LIST {2} OF AngleAXIS;
    END GeoEllipsoidal;

    ASSOCIATION EllCSEllips =
      GeoEllipsoidalRef -- {*} GeoEllipsoidal;
      EllipsoidRef -- {1} Ellipsoid;
    END EllCSEllips;


    !! Mappings between coordinate systems
    !! ***********************************

    ASSOCIATION ToGeoEllipsoidal =
      From -- {0..*} GeoCartesian3D;
      To -- {0..*} GeoEllipsoidal;
      ToHeight -- {0..*} GeoHeight;
    MANDATORY CONSTRAINT
      ToHeight -> System == #ellipsoidal;
    MANDATORY CONSTRAINT
      To -> EllipsoidRef -> Name == ToHeight -> EllipsoidRef -> Name;
    END ToGeoEllipsoidal;

    ASSOCIATION ToGeoCartesian3D =
      From2 -- {0..*} GeoEllipsoidal;
      FromHeight-- {0..*} GeoHeight;
      To3 -- {0..*} GeoCartesian3D;
    MANDATORY CONSTRAINT
      FromHeight -> System == #ellipsoidal;
    MANDATORY CONSTRAINT
      From2 -> EllipsoidRef -> Name == FromHeight -> EllipsoidRef -> Name;
    END ToGeoCartesian3D;

    ASSOCIATION BidirectGeoCartesian2D =
      From -- {0..*} GeoCartesian2D;
      To -- {0..*} GeoCartesian2D;
    END BidirectGeoCartesian2D;

    ASSOCIATION BidirectGeoCartesian3D =
      From -- {0..*} GeoCartesian3D;
      To2 -- {0..*} GeoCartesian3D;
      Precision: MANDATORY (
        exact,
        measure_based);
      ShiftAxis1: MANDATORY -10000.000 .. 10000.000 [INTERLIS.m];
      ShiftAxis2: MANDATORY -10000.000 .. 10000.000 [INTERLIS.m];
      ShiftAxis3: MANDATORY -10000.000 .. 10000.000 [INTERLIS.m];
      RotationAxis1: Angle_DMS_90;
      RotationAxis2: Angle_DMS_90;
      RotationAxis3: Angle_DMS_90;
      NewScale: 0.000001 .. 1000000.000000;
    END BidirectGeoCartesian3D;

    ASSOCIATION BidirectGeoEllipsoidal =
      From4 -- {0..*} GeoEllipsoidal;
      To4 -- {0..*} GeoEllipsoidal;
    END BidirectGeoEllipsoidal;

    ASSOCIATION MapProjection (ABSTRACT) =
      From5 -- {0..*} GeoEllipsoidal;
      To5 -- {0..*} GeoCartesian2D;
      FromCo1_FundPt: MANDATORY Angle_DMS_90;
      FromCo2_FundPt: MANDATORY Angle_DMS_90;
      ToCoord1_FundPt: MANDATORY -10000000 .. +10000000 [INTERLIS.m];
      ToCoord2_FundPt: MANDATORY -10000000 .. +10000000 [INTERLIS.m];
    END MapProjection;

    ASSOCIATION TransverseMercator EXTENDS MapProjection =
    END TransverseMercator;

    ASSOCIATION SwissProjection EXTENDS MapProjection =
      IntermFundP1: MANDATORY Angle_DMS_90;
      IntermFundP2: MANDATORY Angle_DMS_90;
    END SwissProjection;

    ASSOCIATION Mercator EXTENDS MapProjection =
    END Mercator;

    ASSOCIATION ObliqueMercator EXTENDS MapProjection =
    END ObliqueMercator;

    ASSOCIATION Lambert EXTENDS MapProjection =
    END Lambert;

    ASSOCIATION Polyconic EXTENDS MapProjection =
    END Polyconic;

    ASSOCIATION Albus EXTENDS MapProjection =
    END Albus;

    ASSOCIATION Azimutal EXTENDS MapProjection =
    END Azimutal;

    ASSOCIATION Stereographic EXTENDS MapProjection =
    END Stereographic;

    ASSOCIATION HeightConversion =
      FromHeight -- {0..*} GeoHeight;
      ToHeight -- {0..*} GeoHeight;
      Definition: TEXT*70;
    END HeightConversion;

  END CoordsysTopic;

END CoordSys.

',1795263000348);
INSERT INTO "T_ILI2DB_MODEL" VALUES('CHBase_Part4_ADMINISTRATIVEUNITS_V1.ili','2.3','CHAdminCodes_V1 AdministrativeUnits_V1{ CHAdminCodes_V1 InternationalCodes_V1 Dictionaries_V1 Localisation_V1 INTERLIS} AdministrativeUnitsCH_V1{ CHAdminCodes_V1 InternationalCodes_V1 LocalisationCH_V1 AdministrativeUnits_V1 INTERLIS}','/* ########################################################################
   CHBASE - BASE MODULES OF THE SWISS FEDERATION FOR MINIMAL GEODATA MODELS
   ======
   BASISMODULE DES BUNDES           MODULES DE BASE DE LA CONFEDERATION
   FÜR MINIMALE GEODATENMODELLE     POUR LES MODELES DE GEODONNEES MINIMAUX
   
   PROVIDER: GKG/KOGIS - GCS/COSIG             CONTACT: models@geo.admin.ch
   PUBLISHED: 2011-08-30
   ########################################################################
*/

INTERLIS 2.3;

/* ########################################################################
   ########################################################################
   PART IV -- ADMINISTRATIVE UNITS
   - Package CHAdminCodes
   - Package AdministrativeUnits
   - Package AdministrativeUnitsCH
*/

!! Version    | Who   | Modification
!!------------------------------------------------------------------------------
!! 2018-02-19 | KOGIS | Enumeration CHCantonCode adapted (FL and CH added)
!! 2020-04-24 | KOGIS | Constraint in Association Hierarchy in Model AdministrativeUnitsCH_V1 corrected (#CHE)
!! 2020-08-25 | KOGIS | Classes AdministrativeUnit and AdministrativeUnion declared as not abstract
!! 2022-10-06 | KOGIS | UNIQUE constraint in class AdministrativeUnits_V1.CountryNamesTranslation corrected

!! ########################################################################
!!@technicalContact=mailto:models@geo.admin.ch
!!@furtherInformation=https://www.geo.admin.ch/de/geoinformation-schweiz/geobasisdaten/geodata-models.html
TYPE MODEL CHAdminCodes_V1 (en)
  AT "http://www.geo.admin.ch" VERSION "2018-02-19" =

  DOMAIN
    CHCantonCode = (ZH,BE,LU,UR,SZ,OW,NW,GL,ZG,FR,SO,BS,BL,SH,AR,AI,SG,
                    GR,AG,TG,TI,VD,VS,NE,GE,JU,FL,CH);

    CHMunicipalityCode = 1..9999;  !! BFS-Nr

END CHAdminCodes_V1.

!! ########################################################################
!!@technicalContact=mailto:models@geo.admin.ch
!!@furtherInformation=https://www.geo.admin.ch/internet/geoportal/de/home/topics/geobasedata/models.html
MODEL AdministrativeUnits_V1 (en)
  AT "http://www.geo.admin.ch" VERSION "2022-10-06" =

  IMPORTS UNQUALIFIED INTERLIS;
  IMPORTS UNQUALIFIED CHAdminCodes_V1;
  IMPORTS UNQUALIFIED InternationalCodes_V1;
  IMPORTS Localisation_V1;
  IMPORTS Dictionaries_V1;

  TOPIC AdministrativeUnits (ABSTRACT) =

    CLASS AdministrativeElement (ABSTRACT) =
    END AdministrativeElement;

    CLASS AdministrativeUnit EXTENDS AdministrativeElement =
    END AdministrativeUnit;

    ASSOCIATION Hierarchy =
      UpperLevelUnit (EXTERNAL) -<> {0..1} AdministrativeUnit;
      LowerLevelUnit -- AdministrativeUnit;
    END Hierarchy;

    CLASS AdministrativeUnion EXTENDS AdministrativeElement =
    END AdministrativeUnion;

    ASSOCIATION UnionMembers =
      Union -<> AdministrativeUnion;
      Member -- AdministrativeElement; 
    END UnionMembers;

  END AdministrativeUnits;

  TOPIC Countries EXTENDS AdministrativeUnits =

    CLASS Country EXTENDS AdministrativeUnit =
      Code: MANDATORY CountryCode_ISO3166_1;
    UNIQUE Code;
    END Country;

  END Countries;

  TOPIC CountryNames EXTENDS Dictionaries_V1.Dictionaries =
    DEPENDS ON AdministrativeUnits_V1.Countries;

    STRUCTURE CountryName EXTENDS Entry =
      Code: MANDATORY CountryCode_ISO3166_1;
    END CountryName;
      
    CLASS CountryNamesTranslation EXTENDS Dictionary  =
      Entries(EXTENDED): LIST OF CountryName;
    UNIQUE (LOCAL) Entries: Code;
    EXISTENCE CONSTRAINT
      Entries->Code REQUIRED IN AdministrativeUnits_V1.Countries.Country: Code;
    END CountryNamesTranslation;

  END CountryNames;

  TOPIC Agencies (ABSTRACT) =
    DEPENDS ON AdministrativeUnits_V1.AdministrativeUnits;

    CLASS Agency (ABSTRACT) =
    END Agency;

    ASSOCIATION Authority =
      Supervisor (EXTERNAL) -<> {1..1} Agency OR AdministrativeUnits_V1.AdministrativeUnits.AdministrativeElement;
      Agency -- Agency;
    END Authority;

    ASSOCIATION Organisation =
      Orderer (EXTERNAL) -- Agency OR AdministrativeUnits_V1.AdministrativeUnits.AdministrativeElement;
      Executor -- Agency;
    END Organisation;

  END Agencies;

END AdministrativeUnits_V1.

!! ########################################################################
!!@technicalContact=mailto:models@geo.admin.ch
!!@furtherInformation=https://www.geo.admin.ch/de/geoinformation-schweiz/geobasisdaten/geodata-models.html
MODEL AdministrativeUnitsCH_V1 (en)
  AT "http://www.geo.admin.ch" VERSION "2020-04-24" =

  IMPORTS UNQUALIFIED INTERLIS;
  IMPORTS UNQUALIFIED CHAdminCodes_V1;
  IMPORTS UNQUALIFIED InternationalCodes_V1;
  IMPORTS LocalisationCH_V1;
  IMPORTS AdministrativeUnits_V1;

  TOPIC CHCantons EXTENDS AdministrativeUnits_V1.AdministrativeUnits =
    DEPENDS ON AdministrativeUnits_V1.Countries;

    CLASS CHCanton EXTENDS AdministrativeUnit =
      Code: MANDATORY CHCantonCode;
      Name: LocalisationCH_V1.MultilingualText;
      Web: URI;
    UNIQUE Code;
    END CHCanton;

    ASSOCIATION Hierarchy (EXTENDED) =
      UpperLevelUnit (EXTENDED, EXTERNAL) -<> {1..1} AdministrativeUnits_V1.Countries.Country;
      LowerLevelUnit (EXTENDED) -- CHCanton;
    MANDATORY CONSTRAINT
      UpperLevelUnit->Code == #CHE;
    END Hierarchy;

  END CHCantons;

  TOPIC CHDistricts EXTENDS AdministrativeUnits_V1.AdministrativeUnits =
    DEPENDS ON AdministrativeUnitsCH_V1.CHCantons;

    CLASS CHDistrict EXTENDS AdministrativeUnit =
      ShortName: MANDATORY TEXT*20;
      Name: LocalisationCH_V1.MultilingualText;
      Web: MANDATORY URI;
    END CHDistrict;

    ASSOCIATION Hierarchy (EXTENDED) =
      UpperLevelUnit (EXTENDED, EXTERNAL) -<> {1..1} AdministrativeUnitsCH_V1.CHCantons.CHCanton;
      LowerLevelUnit (EXTENDED) -- CHDistrict;
    UNIQUE UpperLevelUnit->Code, LowerLevelUnit->ShortName;
    END Hierarchy;

  END CHDistricts;

  TOPIC CHMunicipalities EXTENDS AdministrativeUnits_V1.AdministrativeUnits =
    DEPENDS ON AdministrativeUnitsCH_V1.CHCantons;
    DEPENDS ON AdministrativeUnitsCH_V1.CHDistricts;

    CLASS CHMunicipality EXTENDS AdministrativeUnit =
      Code: MANDATORY CHMunicipalityCode;
      Name: LocalisationCH_V1.MultilingualText;
      Web: URI;
    UNIQUE Code;
    END CHMunicipality;

    ASSOCIATION Hierarchy (EXTENDED) =
      UpperLevelUnit (EXTENDED, EXTERNAL) -<> {1..1} AdministrativeUnitsCH_V1.CHCantons.CHCanton
      OR AdministrativeUnitsCH_V1.CHDistricts.CHDistrict;
      LowerLevelUnit (EXTENDED) -- CHMunicipality;
    END Hierarchy;

  END CHMunicipalities;

  TOPIC CHAdministrativeUnions EXTENDS AdministrativeUnits_V1.AdministrativeUnits =
    DEPENDS ON AdministrativeUnits_V1.Countries;
    DEPENDS ON AdministrativeUnitsCH_V1.CHCantons;
    DEPENDS ON AdministrativeUnitsCH_V1.CHDistricts;
    DEPENDS ON AdministrativeUnitsCH_V1.CHMunicipalities;

    CLASS AdministrativeUnion (EXTENDED) =
    OID AS UUIDOID;
      Name: LocalisationCH_V1.MultilingualText;
      Web: URI;
      Description: LocalisationCH_V1.MultilingualMText;
    END AdministrativeUnion;

  END CHAdministrativeUnions;

  TOPIC CHAgencies EXTENDS AdministrativeUnits_V1.Agencies =
    DEPENDS ON AdministrativeUnits_V1.Countries;
    DEPENDS ON AdministrativeUnitsCH_V1.CHCantons;
    DEPENDS ON AdministrativeUnitsCH_V1.CHDistricts;
    DEPENDS ON AdministrativeUnitsCH_V1.CHMunicipalities;

    CLASS Agency (EXTENDED) =
    OID AS UUIDOID;
      Name: LocalisationCH_V1.MultilingualText;
      Web: URI;
      Description: LocalisationCH_V1.MultilingualMText;
    END Agency;

  END CHAgencies;

END AdministrativeUnitsCH_V1.

!! ########################################################################
',1795263000348);
INSERT INTO "T_ILI2DB_MODEL" VALUES('Cultural_Heritage_Points.ili','2.3','Cultural_Heritage_Points{ GeometryCHLV95_V1 CHAdminCodes_V1}','INTERLIS 2.3;

/* Target model for Exercise M.7, Task 7: the harmonised cultural-heritage points
   that Task 6 builds in SQL (result_NN.kulturerbe_punkte) - here as a model, so the
   result can be checked against something. Students get this model.
   One class for points from both inventories:
     KGS  (KGS_PBC_V2_2, Swiss inventory of cultural property of national importance)
     ISOS (ISOS_V2, federal inventory of sites of national importance)
   The canton is the official code list (CHAdminCodes_V1), not free text: a value
   that is not a canton code is an error the validator reports - in SQL it is just
   another string in the column. */

MODEL Cultural_Heritage_Points (en) AT "http://www.gis.ethz.ch" VERSION "2026-11-20" =
  IMPORTS GeometryCHLV95_V1, CHAdminCodes_V1;

  TOPIC Heritage =

    CLASS HeritagePoint =
      /** Which inventory the point comes from */
      Source : MANDATORY (KGS, ISOS);
      /** Its identifier there: KGS object number or ISOS id */
      SourceId : MANDATORY TEXT*20;
      Description : MANDATORY TEXT*1000;
      Canton : MANDATORY CHAdminCodes_V1.CHCantonCode;
      Municipality : MANDATORY TEXT*200;
      /** national: KGS category A, every ISOS site; regional: KGS category B */
      Significance : MANDATORY (national, regional);
      Position : MANDATORY GeometryCHLV95_V1.Coord2;
    UNIQUE Source, SourceId;
    END HeritagePoint;

  END Heritage;

END Cultural_Heritage_Points.
',1795263000348);
INSERT INTO "T_ILI2DB_MODEL" VALUES('CHBase_Part2_LOCALISATION_V1.ili','2.3','InternationalCodes_V1 Localisation_V1{ InternationalCodes_V1} LocalisationCH_V1{ InternationalCodes_V1 Localisation_V1} Dictionaries_V1{ InternationalCodes_V1} DictionariesCH_V1{ InternationalCodes_V1 Dictionaries_V1}','/* ########################################################################
   CHBASE - BASE MODULES OF THE SWISS FEDERATION FOR MINIMAL GEODATA MODELS
   ======
   BASISMODULE DES BUNDES           MODULES DE BASE DE LA CONFEDERATION
   FÜR MINIMALE GEODATENMODELLE     POUR LES MODELES DE GEODONNEES MINIMAUX
   
   PROVIDER: GKG/KOGIS - GCS/COSIG             CONTACT: models@geo.admin.ch
   PUBLISHED: 2011-08-30
   ########################################################################
*/

INTERLIS 2.3;

/* ########################################################################
   ########################################################################
   PART II -- LOCALISATION
   - Package InternationalCodes
   - Packages Localisation, LocalisationCH
   - Packages Dictionaries, DictionariesCH
*/

!! ########################################################################
!!@technicalContact=mailto:models@geo.admin.ch
!!@furtherInformation=http://www.geo.admin.ch/internet/geoportal/de/home/topics/geobasedata/models.html
TYPE MODEL InternationalCodes_V1 (en)
  AT "http://www.geo.admin.ch" VERSION "2011-08-30" =

  DOMAIN
    LanguageCode_ISO639_1 = (de,fr,it,rm,en,
      aa,ab,af,am,ar,as,ay,az,ba,be,bg,bh,bi,bn,bo,br,ca,co,cs,cy,da,dz,el,
      eo,es,et,eu,fa,fi,fj,fo,fy,ga,gd,gl,gn,gu,ha,he,hi,hr,hu,hy,ia,id,ie,
      ik,is,iu,ja,jw,ka,kk,kl,km,kn,ko,ks,ku,ky,la,ln,lo,lt,lv,mg,mi,mk,ml,
      mn,mo,mr,ms,mt,my,na,ne,nl,no,oc,om,or,pa,pl,ps,pt,qu,rn,ro,ru,rw,sa,
      sd,sg,sh,si,sk,sl,sm,sn,so,sq,sr,ss,st,su,sv,sw,ta,te,tg,th,ti,tk,tl,
      tn,to,tr,ts,tt,tw,ug,uk,ur,uz,vi,vo,wo,xh,yi,yo,za,zh,zu);

    CountryCode_ISO3166_1 = (CHE,
      ABW,AFG,AGO,AIA,ALA,ALB,AND_,ANT,ARE,ARG,ARM,ASM,ATA,ATF,ATG,AUS,
      AUT,AZE,BDI,BEL,BEN,BFA,BGD,BGR,BHR,BHS,BIH,BLR,BLZ,BMU,BOL,BRA,
      BRB,BRN,BTN,BVT,BWA,CAF,CAN,CCK,CHL,CHN,CIV,CMR,COD,COG,COK,COL,
      COM,CPV,CRI,CUB,CXR,CYM,CYP,CZE,DEU,DJI,DMA,DNK,DOM,DZA,ECU,EGY,
      ERI,ESH,ESP,EST,ETH,FIN,FJI,FLK,FRA,FRO,FSM,GAB,GBR,GEO,GGY,GHA,
      GIB,GIN,GLP,GMB,GNB,GNQ,GRC,GRD,GRL,GTM,GUF,GUM,GUY,HKG,HMD,HND,
      HRV,HTI,HUN,IDN,IMN,IND,IOT,IRL,IRN,IRQ,ISL,ISR,ITA,JAM,JEY,JOR,
      JPN,KAZ,KEN,KGZ,KHM,KIR,KNA,KOR,KWT,LAO,LBN,LBR,LBY,LCA,LIE,LKA,
      LSO,LTU,LUX,LVA,MAC,MAR,MCO,MDA,MDG,MDV,MEX,MHL,MKD,MLI,MLT,MMR,
      MNE,MNG,MNP,MOZ,MRT,MSR,MTQ,MUS,MWI,MYS,MYT,NAM,NCL,NER,NFK,NGA,
      NIC,NIU,NLD,NOR,NPL,NRU,NZL,OMN,PAK,PAN,PCN,PER,PHL,PLW,PNG,POL,
      PRI,PRK,PRT,PRY,PSE,PYF,QAT,REU,ROU,RUS,RWA,SAU,SDN,SEN,SGP,SGS,
      SHN,SJM,SLB,SLE,SLV,SMR,SOM,SPM,SRB,STP,SUR,SVK,SVN,SWE,SWZ,SYC,
      SYR,TCA,TCD,TGO,THA,TJK,TKL,TKM,TLS,TON,TTO,TUN,TUR,TUV,TWN,TZA,
      UGA,UKR,UMI,URY,USA,UZB,VAT,VCT,VEN,VGB,VIR,VNM,VUT,WLF,WSM,YEM,
      ZAF,ZMB,ZWE);

END InternationalCodes_V1.

!! ########################################################################
!!@technicalContact=mailto:models@geo.admin.ch
!!@furtherInformation=http://www.geo.admin.ch/internet/geoportal/de/home/topics/geobasedata/models.html
TYPE MODEL Localisation_V1 (en)
  AT "http://www.geo.admin.ch" VERSION "2011-08-30" =

  IMPORTS UNQUALIFIED InternationalCodes_V1;

  STRUCTURE LocalisedText =
    Language: LanguageCode_ISO639_1;
    Text: MANDATORY TEXT;
  END LocalisedText;
  
  STRUCTURE LocalisedMText =
    Language: LanguageCode_ISO639_1;
    Text: MANDATORY MTEXT;
  END LocalisedMText;

  STRUCTURE MultilingualText =
    LocalisedText : BAG {1..*} OF LocalisedText;
    UNIQUE (LOCAL) LocalisedText:Language;
  END MultilingualText;  
  
  STRUCTURE MultilingualMText =
    LocalisedText : BAG {1..*} OF LocalisedMText;
    UNIQUE (LOCAL) LocalisedText:Language;
  END MultilingualMText;

END Localisation_V1.

!! ########################################################################
!!@technicalContact=mailto:models@geo.admin.ch
!!@furtherInformation=http://www.geo.admin.ch/internet/geoportal/de/home/topics/geobasedata/models.html
TYPE MODEL LocalisationCH_V1 (en)
  AT "http://www.geo.admin.ch" VERSION "2011-08-30" =

  IMPORTS UNQUALIFIED InternationalCodes_V1;
  IMPORTS Localisation_V1;

  STRUCTURE LocalisedText EXTENDS Localisation_V1.LocalisedText =
  MANDATORY CONSTRAINT
    Language == #de OR
    Language == #fr OR
    Language == #it OR
    Language == #rm OR
    Language == #en;
  END LocalisedText;
  
  STRUCTURE LocalisedMText EXTENDS Localisation_V1.LocalisedMText =
  MANDATORY CONSTRAINT
    Language == #de OR
    Language == #fr OR
    Language == #it OR
    Language == #rm OR
    Language == #en;
  END LocalisedMText;

  STRUCTURE MultilingualText EXTENDS Localisation_V1.MultilingualText =
    LocalisedText(EXTENDED) : BAG {1..*} OF LocalisedText;
  END MultilingualText;  
  
  STRUCTURE MultilingualMText EXTENDS Localisation_V1.MultilingualMText =
    LocalisedText(EXTENDED) : BAG {1..*} OF LocalisedMText;
  END MultilingualMText;

END LocalisationCH_V1.

!! ########################################################################
!!@technicalContact=mailto:models@geo.admin.ch
!!@furtherInformation=http://www.geo.admin.ch/internet/geoportal/de/home/topics/geobasedata/models.html
MODEL Dictionaries_V1 (en)
  AT "http://www.geo.admin.ch" VERSION "2011-08-30" =

  IMPORTS UNQUALIFIED InternationalCodes_V1;

  TOPIC Dictionaries (ABSTRACT) =

    STRUCTURE Entry (ABSTRACT) =
      Text: MANDATORY TEXT;
    END Entry;
      
    CLASS Dictionary =
      Language: MANDATORY LanguageCode_ISO639_1;
      Entries: LIST OF Entry;
    END Dictionary;

  END Dictionaries;

END Dictionaries_V1.

!! ########################################################################
!!@technicalContact=mailto:models@geo.admin.ch
!!@furtherInformation=http://www.geo.admin.ch/internet/geoportal/de/home/topics/geobasedata/models.html
MODEL DictionariesCH_V1 (en)
  AT "http://www.geo.admin.ch" VERSION "2011-08-30" =

  IMPORTS UNQUALIFIED InternationalCodes_V1;
  IMPORTS Dictionaries_V1;

  TOPIC Dictionaries (ABSTRACT) EXTENDS Dictionaries_V1.Dictionaries =

    CLASS Dictionary (EXTENDED) =
    MANDATORY CONSTRAINT
      Language == #de OR
      Language == #fr OR
      Language == #it OR
      Language == #rm OR
      Language == #en;
    END Dictionary;

  END Dictionaries;

END DictionariesCH_V1.

!! ########################################################################
',1795263000348);
INSERT INTO "T_ILI2DB_MODEL" VALUES('Units-20120220.ili','2.3','Units','!! File Units.ili Release 2012-02-20

INTERLIS 2.3;

!! 2012-02-20 definition of "Bar [bar]" corrected
!!@precursorVersion = 2005-06-06

CONTRACTED TYPE MODEL Units (en) AT "http://www.interlis.ch/models"
  VERSION "2012-02-20" =

  UNIT
    !! abstract Units
    Area (ABSTRACT) = (INTERLIS.LENGTH*INTERLIS.LENGTH);
    Volume (ABSTRACT) = (INTERLIS.LENGTH*INTERLIS.LENGTH*INTERLIS.LENGTH);
    Velocity (ABSTRACT) = (INTERLIS.LENGTH/INTERLIS.TIME);
    Acceleration (ABSTRACT) = (Velocity/INTERLIS.TIME);
    Force (ABSTRACT) = (INTERLIS.MASS*INTERLIS.LENGTH/INTERLIS.TIME/INTERLIS.TIME);
    Pressure (ABSTRACT) = (Force/Area);
    Energy (ABSTRACT) = (Force*INTERLIS.LENGTH);
    Power (ABSTRACT) = (Energy/INTERLIS.TIME);
    Electric_Potential (ABSTRACT) = (Power/INTERLIS.ELECTRIC_CURRENT);
    Frequency (ABSTRACT) = (INTERLIS.DIMENSIONLESS/INTERLIS.TIME);

    Millimeter [mm] = 0.001 [INTERLIS.m];
    Centimeter [cm] = 0.01 [INTERLIS.m];
    Decimeter [dm] = 0.1 [INTERLIS.m];
    Kilometer [km] = 1000 [INTERLIS.m];

    Square_Meter [m2] EXTENDS Area = (INTERLIS.m*INTERLIS.m);
    Cubic_Meter [m3] EXTENDS Volume = (INTERLIS.m*INTERLIS.m*INTERLIS.m);

    Minute [min] = 60 [INTERLIS.s];
    Hour [h] = 60 [min];
    Day [d] = 24 [h];

    Kilometer_per_Hour [kmh] EXTENDS Velocity = (km/h);
    Meter_per_Second [ms] = 3.6 [kmh];
    Newton [N] EXTENDS Force = (INTERLIS.kg*INTERLIS.m/INTERLIS.s/INTERLIS.s);
    Pascal [Pa] EXTENDS Pressure = (N/m2);
    Joule [J] EXTENDS Energy = (N*INTERLIS.m);
    Watt [W] EXTENDS Power = (J/INTERLIS.s);
    Volt [V] EXTENDS Electric_Potential = (W/INTERLIS.A);

    Inch [in] = 2.54 [cm];
    Foot [ft] = 0.3048 [INTERLIS.m];
    Mile [mi] = 1.609344 [km];

    Are [a] = 100 [m2];
    Hectare [ha] = 100 [a];
    Square_Kilometer [km2] = 100 [ha];
    Acre [acre] = 4046.873 [m2];

    Liter [L] = 1 / 1000 [m3];
    US_Gallon [USgal] = 3.785412 [L];

    Angle_Degree = 180 / PI [INTERLIS.rad];
    Angle_Minute = 1 / 60 [Angle_Degree];
    Angle_Second = 1 / 60 [Angle_Minute];

    Gon = 200 / PI [INTERLIS.rad];

    Gram [g] = 1 / 1000 [INTERLIS.kg];
    Ton [t] = 1000 [INTERLIS.kg];
    Pound [lb] = 0.4535924 [INTERLIS.kg];

    Calorie [cal] = 4.1868 [J];
    Kilowatt_Hour [kWh] = 0.36E7 [J];

    Horsepower = 746 [W];

    Techn_Atmosphere [at] = 98066.5 [Pa];
    Atmosphere [atm] = 101325 [Pa];
    Bar [bar] = 100000 [Pa];
    Millimeter_Mercury [mmHg] = 133.3224 [Pa];
    Torr = 133.3224 [Pa]; !! Torr = [mmHg]

    Decibel [dB] = FUNCTION // 10**(dB/20) * 0.00002 // [Pa];

    Degree_Celsius [oC] = FUNCTION // oC+273.15 // [INTERLIS.K];
    Degree_Fahrenheit [oF] = FUNCTION // (oF+459.67)/1.8 // [INTERLIS.K];

    CountedObjects EXTENDS INTERLIS.DIMENSIONLESS;

    Hertz [Hz] EXTENDS Frequency = (CountedObjects/INTERLIS.s);
    KiloHertz [KHz] = 1000 [Hz];
    MegaHertz [MHz] = 1000 [KHz];

    Percent = 0.01 [CountedObjects];
    Permille = 0.001 [CountedObjects];

    !! ISO 4217 Currency Abbreviation
    USDollar [USD] EXTENDS INTERLIS.MONEY;
    Euro [EUR] EXTENDS INTERLIS.MONEY;
    SwissFrancs [CHF] EXTENDS INTERLIS.MONEY;

END Units.

',1795263000348);
INSERT INTO "T_ILI2DB_MODEL" VALUES('CHBase_Part1_GEOMETRY_V1.ili','2.3','GeometryCHLV03_V1{ CoordSys Units INTERLIS} GeometryCHLV95_V1{ CoordSys Units INTERLIS}','/* ########################################################################
   CHBASE - BASE MODULES OF THE SWISS FEDERATION FOR MINIMAL GEODATA MODELS
   ======
   BASISMODULE DES BUNDES           MODULES DE BASE DE LA CONFEDERATION
   FÜR MINIMALE GEODATENMODELLE     POUR LES MODELES DE GEODONNEES MINIMAUX
   
   PROVIDER: GKG/KOGIS - GCS/COSIG             CONTACT: models@geo.admin.ch
   PUBLISHED: 2011-0830
   ########################################################################
*/

INTERLIS 2.3;

/* ########################################################################
   ########################################################################
   PART I -- GEOMETRY
   - Package GeometryCHLV03
   - Package GeometryCHLV95
*/

!! ########################################################################

!! Version    | Who   | Modification
!!------------------------------------------------------------------------------
!! 2015-02-20 | KOGIS | WITHOUT OVERLAPS added (line 57, 58, 65 and 66)
!! 2015-11-12 | KOGIS | WITHOUT OVERLAPS corrected (line 57 and 58)
!! 2017-11-27 | KOGIS | Meta-Attributes @furtherInformation adapted and @CRS added (line 31, 44 and 50)
!! 2017-12-04 | KOGIS | Meta-Attribute @CRS corrected

!!@technicalContact=mailto:models@geo.admin.ch
!!@furtherInformation=https://www.geo.admin.ch/de/geoinformation-schweiz/geobasisdaten/geodata-models.html
TYPE MODEL GeometryCHLV03_V1 (en)
  AT "http://www.geo.admin.ch" VERSION "2017-12-04" =

  IMPORTS UNQUALIFIED INTERLIS;
  IMPORTS Units;
  IMPORTS CoordSys;

  REFSYSTEM BASKET BCoordSys ~ CoordSys.CoordsysTopic
    OBJECTS OF GeoCartesian2D: CHLV03
    OBJECTS OF GeoHeight: SwissOrthometricAlt;

  DOMAIN
    !!@CRS=EPSG:21781
    Coord2 = COORD
      460000.000 .. 870000.000 [m] {CHLV03[1]},
       45000.000 .. 310000.000 [m] {CHLV03[2]},
      ROTATION 2 -> 1;

    !!@CRS=EPSG:21781
    Coord3 = COORD
      460000.000 .. 870000.000 [m] {CHLV03[1]},
       45000.000 .. 310000.000 [m] {CHLV03[2]},
        -200.000 ..   5000.000 [m] {SwissOrthometricAlt[1]},
      ROTATION 2 -> 1;

    Surface = SURFACE WITH (STRAIGHTS, ARCS) VERTEX Coord2 WITHOUT OVERLAPS > 0.001;
    Area = AREA WITH (STRAIGHTS, ARCS) VERTEX Coord2 WITHOUT OVERLAPS > 0.001;
    Line = POLYLINE WITH (STRAIGHTS, ARCS) VERTEX Coord2;
    DirectedLine EXTENDS Line = DIRECTED POLYLINE;
    LineWithAltitude = POLYLINE WITH (STRAIGHTS, ARCS) VERTEX Coord3;
    DirectedLineWithAltitude = DIRECTED POLYLINE WITH (STRAIGHTS, ARCS) VERTEX Coord3;
    
    /* minimal overlaps only (2mm) */
    SurfaceWithOverlaps2mm = SURFACE WITH (STRAIGHTS, ARCS) VERTEX Coord2 WITHOUT OVERLAPS > 0.002;
    AreaWithOverlaps2mm = AREA WITH (STRAIGHTS, ARCS) VERTEX Coord2 WITHOUT OVERLAPS > 0.002;

    Orientation = 0.00000 .. 359.99999 CIRCULAR [Units.Angle_Degree] <Coord2>;

    Accuracy = (cm, cm50, m, m10, m50, vague);
    Method = (measured, sketched, calculated);

    STRUCTURE LineStructure = 
      Line: Line;
    END LineStructure;

    STRUCTURE DirectedLineStructure =
      Line: DirectedLine;
    END DirectedLineStructure;

    STRUCTURE MultiLine =
      Lines: BAG {1..*} OF LineStructure;
    END MultiLine;

    STRUCTURE MultiDirectedLine =
      Lines: BAG {1..*} OF DirectedLineStructure;
    END MultiDirectedLine;

    STRUCTURE SurfaceStructure =
      Surface: Surface;
    END SurfaceStructure;

    STRUCTURE MultiSurface =
      Surfaces: BAG {1..*} OF SurfaceStructure;
    END MultiSurface;

END GeometryCHLV03_V1.

!! ########################################################################

!! Version    | Who   | Modification
!!------------------------------------------------------------------------------
!! 2015-02-20 | KOGIS | WITHOUT OVERLAPS added (line 135, 136, 143 and 144)
!! 2015-11-12 | KOGIS | WITHOUT OVERLAPS corrected (line 135 and 136)
!! 2017-11-27 | KOGIS | Meta-Attributes @furtherInformation adapted and @CRS added (line 109, 122 and 128)
!! 2017-12-04 | KOGIS | Meta-Attribute @CRS corrected

!!@technicalContact=mailto:models@geo.admin.ch
!!@furtherInformation=https://www.geo.admin.ch/de/geoinformation-schweiz/geobasisdaten/geodata-models.html
TYPE MODEL GeometryCHLV95_V1 (en)
  AT "http://www.geo.admin.ch" VERSION "2017-12-04" =

  IMPORTS UNQUALIFIED INTERLIS;
  IMPORTS Units;
  IMPORTS CoordSys;

  REFSYSTEM BASKET BCoordSys ~ CoordSys.CoordsysTopic
    OBJECTS OF GeoCartesian2D: CHLV95
    OBJECTS OF GeoHeight: SwissOrthometricAlt;

  DOMAIN
    !!@CRS=EPSG:2056
    Coord2 = COORD
      2460000.000 .. 2870000.000 [m] {CHLV95[1]},
      1045000.000 .. 1310000.000 [m] {CHLV95[2]},
      ROTATION 2 -> 1;

    !!@CRS=EPSG:2056
    Coord3 = COORD
      2460000.000 .. 2870000.000 [m] {CHLV95[1]},
      1045000.000 .. 1310000.000 [m] {CHLV95[2]},
         -200.000 ..   5000.000 [m] {SwissOrthometricAlt[1]},
      ROTATION 2 -> 1;

    Surface = SURFACE WITH (STRAIGHTS, ARCS) VERTEX Coord2 WITHOUT OVERLAPS > 0.001;
    Area = AREA WITH (STRAIGHTS, ARCS) VERTEX Coord2 WITHOUT OVERLAPS > 0.001;
    Line = POLYLINE WITH (STRAIGHTS, ARCS) VERTEX Coord2;
    DirectedLine EXTENDS Line = DIRECTED POLYLINE;
    LineWithAltitude = POLYLINE WITH (STRAIGHTS, ARCS) VERTEX Coord3;
    DirectedLineWithAltitude = DIRECTED POLYLINE WITH (STRAIGHTS, ARCS) VERTEX Coord3;
    
    /* minimal overlaps only (2mm) */
    SurfaceWithOverlaps2mm = SURFACE WITH (STRAIGHTS, ARCS) VERTEX Coord2 WITHOUT OVERLAPS > 0.002;
    AreaWithOverlaps2mm = AREA WITH (STRAIGHTS, ARCS) VERTEX Coord2 WITHOUT OVERLAPS > 0.002;

    Orientation = 0.00000 .. 359.99999 CIRCULAR [Units.Angle_Degree] <Coord2>;

    Accuracy = (cm, cm50, m, m10, m50, vague);
    Method = (measured, sketched, calculated);

    STRUCTURE LineStructure = 
      Line: Line;
    END LineStructure;

    STRUCTURE DirectedLineStructure =
      Line: DirectedLine;
    END DirectedLineStructure;

    STRUCTURE MultiLine =
      Lines: BAG {1..*} OF LineStructure;
    END MultiLine;

    STRUCTURE MultiDirectedLine =
      Lines: BAG {1..*} OF DirectedLineStructure;
    END MultiDirectedLine;

    STRUCTURE SurfaceStructure =
      Surface: Surface;
    END SurfaceStructure;

    STRUCTURE MultiSurface =
      Surfaces: BAG {1..*} OF SurfaceStructure;
    END MultiSurface;

END GeometryCHLV95_V1.

!! ########################################################################
',1795263000348);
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
INSERT INTO "T_ILI2DB_TABLE_PROP" VALUES('heritagepoint','ch.ehi.ili2db.tableKind','CLASS');
CREATE TABLE T_ILI2DB_TRAFO (
  iliname TEXT(1024) NOT NULL
  ,tag TEXT(1024) NOT NULL
  ,setting TEXT(1024) NOT NULL
);
INSERT INTO "T_ILI2DB_TRAFO" VALUES('Cultural_Heritage_Points.Heritage.HeritagePoint','ch.ehi.ili2db.inheritance','newClass');
CREATE TABLE T_KEY_OBJECT (
  T_Key TEXT(30) NOT NULL PRIMARY KEY
  ,T_LastUniqueId INTEGER NOT NULL
  ,T_LastChange DATETIME NOT NULL
  ,T_CreateDate DATETIME NOT NULL
  ,T_User TEXT(40) NOT NULL
);
CREATE TABLE gpkg_contents ( table_name TEXT NOT NULL PRIMARY KEY, data_type TEXT NOT NULL, identifier TEXT UNIQUE, description TEXT DEFAULT '', last_change DATETIME NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now' )), min_x DOUBLE, min_y DOUBLE, max_x DOUBLE, max_y DOUBLE, srs_id INTEGER, CONSTRAINT fk_gc_r_srs_id FOREIGN KEY (srs_id) REFERENCES gpkg_spatial_ref_sys(srs_id));
INSERT INTO "gpkg_contents" VALUES('heritagepoint','features','heritagepoint',NULL,'2026-11-21T13:10:00.310Z',2460000.0,1045000.0,2870000.0,1310000.0,2056);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_BASKET','attributes','T_ILI2DB_BASKET',NULL,'2026-11-21T13:10:00.310Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_DATASET','attributes','T_ILI2DB_DATASET',NULL,'2026-11-21T13:10:00.310Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_INHERITANCE','attributes','T_ILI2DB_INHERITANCE',NULL,'2026-11-21T13:10:00.310Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_SETTINGS','attributes','T_ILI2DB_SETTINGS',NULL,'2026-11-21T13:10:00.310Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_TRAFO','attributes','T_ILI2DB_TRAFO',NULL,'2026-11-21T13:10:00.310Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_MODEL','attributes','T_ILI2DB_MODEL',NULL,'2026-11-21T13:10:00.310Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_CLASSNAME','attributes','T_ILI2DB_CLASSNAME',NULL,'2026-11-21T13:10:00.310Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_ATTRNAME','attributes','T_ILI2DB_ATTRNAME',NULL,'2026-11-21T13:10:00.310Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_COLUMN_PROP','attributes','T_ILI2DB_COLUMN_PROP',NULL,'2026-11-21T13:10:00.310Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_TABLE_PROP','attributes','T_ILI2DB_TABLE_PROP',NULL,'2026-11-21T13:10:00.310Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_KEY_OBJECT','attributes','T_KEY_OBJECT',NULL,'2026-11-21T13:10:00.310Z',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "gpkg_contents" VALUES('T_ILI2DB_META_ATTRS','attributes','T_ILI2DB_META_ATTRS',NULL,'2026-11-21T13:10:00.310Z',NULL,NULL,NULL,NULL,NULL);
CREATE TABLE gpkg_data_column_constraints (  constraint_name TEXT NOT NULL,  constraint_type TEXT NOT NULL,  value TEXT,  min NUMERIC,  min_is_inclusive BOOLEAN,  max NUMERIC,  max_is_inclusive BOOLEAN,  description TEXT,  CONSTRAINT gdcc_ntv UNIQUE (constraint_name, constraint_type, value));
CREATE TABLE gpkg_data_columns (table_name TEXT NOT NULL, column_name TEXT NOT NULL,  name TEXT UNIQUE,  title TEXT,  description TEXT,  mime_type TEXT,  constraint_name TEXT,  CONSTRAINT pk_gdc PRIMARY KEY (table_name, column_name),  CONSTRAINT fk_gdc_tn FOREIGN KEY (table_name) REFERENCES gpkg_contents(table_name));
CREATE TABLE gpkg_extensions (table_name TEXT,column_name TEXT,extension_name TEXT NOT NULL,definition TEXT NOT NULL,scope TEXT NOT NULL,CONSTRAINT ge_tce UNIQUE (table_name, column_name, extension_name));
INSERT INTO "gpkg_extensions" VALUES('gpkg_data_columns','','gpkg_schema','http://www.geopackage.org/spec120/#extension_schema','read-write');
INSERT INTO "gpkg_extensions" VALUES('gpkg_data_column_constraints','','gpkg_schema','http://www.geopackage.org/spec120/#extension_schema','read-write');
CREATE TABLE gpkg_geometry_columns ( table_name TEXT NOT NULL, column_name TEXT NOT NULL, geometry_type_name TEXT NOT NULL, srs_id INTEGER NOT NULL, z TINYINT NOT NULL, m TINYINT NOT NULL, CONSTRAINT pk_geom_cols PRIMARY KEY (table_name, column_name), CONSTRAINT uk_gc_table_name UNIQUE (table_name), CONSTRAINT fk_gc_tn FOREIGN KEY (table_name) REFERENCES gpkg_contents(table_name), CONSTRAINT fk_gc_srs FOREIGN KEY (srs_id) REFERENCES gpkg_spatial_ref_sys (srs_id));
INSERT INTO "gpkg_geometry_columns" VALUES('heritagepoint','aposition','POINT',2056,0,0);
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
CREATE TABLE heritagepoint (
  T_Id INTEGER NOT NULL PRIMARY KEY
  ,T_Ili_Tid TEXT(200) NULL
  ,asource TEXT(255) NULL
  ,sourceid TEXT(20) NULL
  ,adescription TEXT(1000) NULL
  ,canton TEXT(255) NULL
  ,municipality TEXT(200) NULL
  ,significance TEXT(255) NULL
  ,aposition POINT NULL
);
COMMIT;
