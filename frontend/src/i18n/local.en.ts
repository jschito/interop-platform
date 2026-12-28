import type { LocalMessages } from './local.de'

/**
 * English texts of the block "The same without the platform". Same keys as
 * local.de.ts; backend/tests/test_local_commands.py checks that none is missing.
 */
export const localEn: LocalMessages = {
  title: 'The same without the platform',
  intro: (tool, version) =>
    `This service is a front end over ${tool} (${version}), a freely available open-source ` +
    'program. The command below does the same on your own machine — after the course, too.',
  show: 'Show the command for your own machine',
  hide: 'Hide the command',
  shellBash: 'Linux · macOS · Git Bash',
  shellPowerShell: 'Windows PowerShell',
  copy: 'Copy',
  copied: 'Copied',
  incomplete: 'The command appears as soon as the form is filled in far enough to determine it.',
  replaceTitle: 'Replace before running',
  placeholders: {
    '<password>': 'your database password (page "Database access")',
    '<model-folder>':
      'the folder with your own .ili files; leave it out if the model is in the public model ' +
      'repository',
    '<file>': 'your file',
  },
  explainTitle: 'What the arguments mean',
  platformTitle: 'What the platform adds — and why',
  platformIntro:
    'These arguments are not in the command above. The platform adds them because it processes ' +
    "other people's files on a server that is reachable from the internet. Whoever offers such " +
    'a front end needs barriers of this kind.',
  otherWaysTitle: 'Other ways to the same result',
  otherWays: {
    ogr2ogr: [
      'QGIS: right-click the layer → Export → Save Features As … — the same library (GDAL) ' +
        'does the work.',
      'ogr2ogr is already installed with QGIS: in the "OSGeo4W Shell" on Windows, in the ' +
        'terminal elsewhere.',
    ],
    ili2pg: [
      'QGIS plugin Model Baker: its wizard leads through schema import, data import and ' +
        'export, and calls the same program (ili2db) to do it.',
      'For a GeoPackage file instead of PostGIS the program is ili2gpkg; the arguments are ' +
        'the same, with --dbfile in place of the connection.',
    ],
    ilivalidator: [
      'ilivalidator has a user interface of its own: started without any arguments, the ' +
        'program opens a window.',
      'QGIS plugin Model Baker: data can be checked against its model there.',
    ],
  },
  docs: 'Documentation',
  download: 'Download the program',
  explain: {
    // ---------------------------------------------------------------- ogr2ogr
    'ogr.program':
      "ogr2ogr is GDAL's conversion program for vector data. It reads one format and writes " +
      'another.',
    'ogr.f':
      'The output format, as the name of the GDAL driver. Without it, ogr2ogr guesses the ' +
      'format from the file extension.',
    'ogr.dst': 'The destination that is written. With ogr2ogr the destination comes before the source.',
    'ogr.dst_pg':
      'The destination is a PostGIS database: the connection details of your seat. With ' +
      'ogr2ogr the destination comes before the source.',
    'ogr.src': 'The source that is read.',
    'ogr.layer': 'Only these layers of the source are taken. Without it: all of them.',
    'ogr.lco_schema':
      'A layer creation option (-lco) of the PostgreSQL driver: the schema the table is ' +
      'written to.',
    'ogr.lco_geometry_name':
      'The name of the geometry column in the new table. Without it, the column would be ' +
      'called wkb_geometry.',
    'ogr.nlt':
      'The geometry type of the new layer. PROMOTE_TO_MULTI turns polygons into multipolygons ' +
      'and lines into multilines, so that single and multi-part features fit the same column.',
    'ogr.overwrite':
      'An existing table of the same name is dropped and created again. Without it, the ' +
      'second run fails.',
    'ogr.s_srs':
      'The coordinate reference system of the source — needed when the file names none, or ' +
      'the wrong one.',
    'ogr.t_srs': 'The coordinate reference system of the destination: coordinates are reprojected.',
    'ogr.skipfailures':
      'A faulty feature is skipped instead of aborting the conversion; what was skipped is in ' +
      'the log. Where the data has to be complete, leave this out.',
    'ogr.config':
      'Forbids GDAL any access to the network: an uploaded file must not load anything else. ' +
      'With your own files on your own machine this is not needed.',
    'ogr.if':
      'Allows only these input formats. Without the list, a crafted file (a VRT, for ' +
      'instance) could make GDAL read other files of the server.',

    // ------------------------------------------------------------------- Java
    'java.program':
      'ili2pg and ilivalidator are Java programs. A Java runtime (version 8 or later) is ' +
      'needed, but the program itself is not installed.',

    // ----------------------------------------------------------------- ili2pg
    'ili2pg.jar':
      'The program file of ili2pg from the downloaded ZIP. ili2pg is the variant of ili2db ' +
      'for PostGIS.',
    'ili2pg.connection':
      'The connection to the database: host, port, database, user and password of your seat.',
    'ili2pg.dbschema': "The database schema that holds the model's tables.",
    'ili2pg.modeldir':
      'Where ili2pg looks for models (.ili), separated by semicolons: a folder of your own, ' +
      '%ILI_FROM_DB for the models stored in the database by the schema import, and the ' +
      'public model repository models.interlis.ch.',
    'ili2pg.schemaimport':
      'The function: create the table structure from the model, without data yet.',
    'ili2pg.import': 'The function: read data from a transfer file into an existing schema.',
    'ili2pg.export': 'The function: write data from the database as a transfer file.',
    'ili2pg.importTid':
      'The transfer identifiers (TID) of the file are kept in the column t_ili_tid, so that ' +
      'the objects have the same identifier when exported.',
    'ili2pg.dataset':
      'The name under which this delivery is kept in the database. Through it the delivery ' +
      'can later be replaced, deleted or exported on its own.',
    'ili2pg.models': 'The name of the INTERLIS model; several are separated by semicolons.',
    'ili2pg.coalesceCatalogueRef':
      'References to catalogue entries (CHBase) become a plain foreign-key column instead of ' +
      'a table in between.',
    'ili2pg.createNumChecks':
      'The value ranges of numbers in the model become CHECK constraints in the database.',
    'ili2pg.createUnique':
      'The UNIQUE constraints of the model become UNIQUE constraints in the database.',
    'ili2pg.createFk':
      'Associations become foreign keys, with an index on every foreign-key column.',
    'ili2pg.coalesceMulti':
      'The structures MultiSurface, MultiLine and MultiPoint each become one multi-geometry ' +
      'column instead of child tables.',
    'ili2pg.coalesceArray':
      'Structure attributes marked as arrays in the model become an array column.',
    'ili2pg.beautifyEnumDispName':
      'In the display names of enumerations, underscores are replaced by spaces.',
    'ili2pg.createGeomIdx': 'Every geometry column gets a spatial index.',
    'ili2pg.createMetaInfo':
      'Additional tables with information from the model, such as descriptions and units. ' +
      'Model Baker reads them to build forms.',
    'ili2pg.expandMultilingual':
      'Multilingual texts (CHBase MultilingualText) become one column per language instead of ' +
      'a child table.',
    'ili2pg.createTypeConstraint':
      'The column t_type, which names the class of an object where there is inheritance, gets ' +
      'a CHECK constraint with the permitted classes.',
    'ili2pg.createEnumTabsWithId':
      'Every enumeration gets a table with an identifier of its own (t_id); attributes refer ' +
      'to it by foreign key.',
    'ili2pg.createTidCol':
      'Every table gets the column t_ili_tid for the transfer identifier (TID) of the objects.',
    'ili2pg.smart2Inheritance':
      'How inheritance is mapped: abstract classes get no table of their own; their ' +
      'attributes are in the tables of the concrete subclasses.',
    'ili2pg.strokeArcs': 'Arcs are split into short straight segments on import.',
    'ili2pg.createBasketCol':
      'Every table gets the column t_basket: it says which basket, and with it which ' +
      'delivery, an object belongs to. Required for --dataset.',
    'ili2pg.defaultSrs':
      'The coordinate reference system of the geometry columns, as an EPSG code (2056 is LV95).',
    'ili2pg.scripts': 'No SQL script before or after the run (NULL).',
    'ili2pg.createNlsTab':
      'A helper table with the names of the model elements in several languages, for ' +
      'translated models.',
    'ili2pg.iliMetaAttrs': 'No additional file with meta-attributes (NULL).',
    'ili2pg.file':
      'The transfer file (.xtf, .itf or .xml): the source of an import, the destination of an ' +
      'export.',

    // ----------------------------------------------------------- ilivalidator
    'iliv.heap': 'The most memory Java may use. Raise it for large files.',
    'iliv.jar': 'The program file of ilivalidator from the downloaded ZIP.',
    'iliv.modeldir':
      'Where ilivalidator looks for models (.ili), separated by semicolons: a folder of your ' +
      'own and the public model repository. Which model applies is stated in the header of ' +
      'the transfer file.',
    'iliv.log': 'The validation report is also written to this text file.',
    'iliv.models': 'Check against this model instead of the one named in the file header.',
    'iliv.config': 'A configuration file that weakens or switches off individual checks.',
    'iliv.file': 'The transfer file that is checked.',
  },
}
