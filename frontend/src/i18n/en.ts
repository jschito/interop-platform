import type { Messages } from './de'
import { mddtwrEn } from './mddtwr.en'
import { transformEn } from './transform.en'

/** English UI text. Typed against the German source, so no key can be missing. */
export const en: Messages = {
  meta: {
    title: 'GIS Interoperability — Course Platform',
  },
  common: {
    appName: 'GIS Interoperability',
    language: 'Language',
    colorScheme: 'Toggle light/dark',
    copy: 'Copy',
    copied: 'Copied',
    show: 'Show',
    hide: 'Hide',
    cancel: 'Cancel',
    chooseFile: 'Choose a file',
    uploading: 'Uploading file …',
    reupload: 'Upload again',
    targetSchema: 'Target schema',
    chooseSchema: 'Choose a schema',
    claimSeatFirst: 'Claim a seat first',
    backToApp: 'Back to the application',
  },
  nav: {
    overview: 'Overview',
    seat: 'Database access',
    convert: 'Conversion (ogr2ogr)',
    interlis: 'INTERLIS (ili2pg)',
    validate: 'Validation',
    diagram: 'Model diagram',
    data: 'Data & map',
    csv: 'CSV viewer',
    linkedData: 'Linked Data (SPARQL)',
    ogc: 'OGC web services',
    transform: 'Semantic transformation',
    mddtwr: 'Full MDDTWR',
    courses: 'Courses',
    account: 'Account',
    mcp: 'MCP access (GeoAI)',
    privacy: 'Privacy',
    imprint: 'Imprint',
    cookies: 'Cookies',
    logout: 'Sign out',
    menu: 'Menu',
  },
  consent: {
    title: 'Privacy',
    text:
      'This platform only sets a strictly necessary session cookie for signing in. There is no ' +
      'tracking, no analytics cookies and no third-party content. If you like, your browser can ' +
      'also remember your language and colour scheme.',
    more: 'More in the',
    policyLink: 'privacy policy',
    settings: 'Settings',
    necessaryOnly: 'Necessary only',
    acceptAll: 'Accept all',
    dialogTitle: 'Cookie settings',
    save: 'Save selection',
  },
  auth: {
    tagline: 'Course platform for PostGIS, ogr2ogr and INTERLIS',
    login: 'Sign in',
    register: 'Register',
    email: 'Email',
    password: 'Password',
    name: 'Name',
    minLength: (n: number) => `At least ${n} characters`,
    courseCode: 'Course code',
    courseCodeExample: 'e.g. iat26',
    enrollmentKey: 'Enrolment key',
    createAccount: 'Create account',
    registerHint:
      'You can only register with the course code and enrolment key you received from your ' +
      'instructor.',
    forgotPassword: 'Forgot your password? Please contact your instructor.',
    sessionExpired: 'Your session has expired. Please sign in again.',
  },
  overview: {
    welcome: (name: string) => (name ? `Welcome, ${name}` : 'Welcome'),
    yourAccess: 'Your database access',
    accessSummary: (role: string, host: string) => `User ${role} on ${host}`,
    showCredentials: 'Show credentials',
    noSeat: 'Claim a seat first to get your personal database access.',
    claimSeat: 'Claim a seat',
    localIntro:
      'This copy is yours alone: no sign-in, no course. Your database is ready, and ' +
      'all tools run on this computer.',
    steps: {
      federal: {
        title: 'Get the federal data',
        text: 'Load the inventories of cultural property (KGS) and heritage sites (ISOS) once.',
      },
      seat: {
        title: 'Get access',
        text: 'Claim a seat and get the connection details for QGIS.',
      },
      interlis: {
        title: 'Import INTERLIS',
        text: 'Import a model as a schema, then load catalogue and inventory data.',
      },
      validate: {
        title: 'Validate data',
        text: 'Check a transfer file against its model and understand the findings.',
      },
      convert: {
        title: 'Convert formats',
        text: 'Switch between GeoPackage, Shapefile, GeoJSON, GML, DXF … with ogr2ogr.',
      },
      data: {
        title: 'Explore data',
        text: 'Inspect your own tables on a map, as an attribute table or with SQL.',
      },
      csv: {
        title: 'Inspect CSV',
        text: 'Filter and chart a CSV file — right in the browser, without uploading it.',
      },
    },
    recentJobs: 'Recent jobs',
    exportData: 'Export my data',
    exportFileName: 'my-data.json',
    noJobs: 'No jobs yet.',
  },
  jobs: {
    status: {
      queued: 'queued',
      running: 'running',
      succeeded: 'succeeded',
      failed: 'failed',
      cancelled: 'cancelled',
    },
    kind: {
      ogr2ogr: 'Conversion (ogr2ogr)',
      ili2pg_schemaimport: 'Schema import (ili2pg)',
      ili2pg_import: 'Data import (ili2pg)',
      ili2pg_export: 'Export (ili2pg)',
      ilivalidator: 'Validation (ilivalidator)',
      ili2py_diagram: 'Model diagram (ili2c, ili2py)',
      umlt_setup: 'Compile models, load data (ili2c, ili2gpkg)',
      umlt_transform: 'Semantic transformation (UMLT)',
      ogr_to_interlis: 'Original data → INTERLIS (ogr2ogr, ili2gpkg)',
      interlis_to_ogr: 'INTERLIS → output format (ogr2ogr)',
      federal_data: 'Federal data (download, ilivalidator)',
    },
    download: 'Download result',
    failed: 'Failed',
  },
  seat: {
    title: 'Database access',
    noSeat:
      'You do not have a seat yet. Enter the course code and enrolment key to get your ' +
      'personal database access.',
    localHint:
      'Your own database on this computer, with one schema each for KGS, ISOS and results. ' +
      'These are the connection details for QGIS, pgAdmin or psql.',
    staffHint:
      'You run this platform: seats belong to a course, and you choose its code and enrolment ' +
      'key yourself when you create it. Then enter both here.',
    staffLink: 'Create a course',
    claim: 'Claim a seat',
    copyUri: 'Copy connection URI',
    host: 'Host',
    port: 'Port',
    database: 'Database',
    user: 'User',
    password: 'Password',
    sslMode: 'SSL mode',
    schemas: 'Your schemas',
    qgis:
      'Layer → Data Source Manager → PostgreSQL → New. Enter host, port, database and user as ' +
      'shown above and set the SSL mode to `require`. Your `search_path` is already set to your ' +
      'own schemas.',
    accessOpen: (until: string) =>
      'The database can be reached from outside — by QGIS, pgAdmin and the command line — up to ' +
      `and including **${until}**.`,
    accessOpensOn: (from: string) =>
      'The database **cannot be reached from outside** right now; it opens on ' +
      `**${from}**, when the course starts. The pages of this platform work regardless.`,
    accessClosed:
      'The database **cannot be reached from outside** right now, because no course is running. ' +
      'The pages of this platform work regardless.',
  },
  convert: {
    title: 'Conversion with ogr2ogr',
    intro:
      'Upload a vector file (Shapefile as ZIP, GeoPackage, GeoJSON, GML, DXF, KML …) and convert ' +
      'it to another format — or straight into your own PostGIS schema.',
    file: 'File',
    previousUpload: 'Or use a file you uploaded before',
    targetFormat: 'Target format',
    fileName: 'File name',
    defaultFileName: 'converted',
    targetCrs: 'Target CRS (optional)',
    run: 'Convert',
    needFile: 'Choose a file first. It is uploaded automatically and can then be converted.',
    needSchema:
      'Converting to PostGIS needs a course seat with its own schema. Without a seat you can ' +
      'still convert to a file format.',
    formatLabels: {
      'ESRI Shapefile': 'Shapefile (zipped)',
      PostgreSQL: 'PostGIS (your schema)',
    },
  },
  interlis: {
    title: 'INTERLIS import with ili2pg',
    intro:
      'Import the model as a schema first, then load catalogue and inventory data. The options ' +
      'are exactly those of the original course script.',
    schemaDescription: 'One of your own schemas',
    step1: '1. Schema',
    step1Description: 'Import the model',
    model: 'INTERLIS model',
    modelExample: 'e.g. KGS_PBC_V2_2 or ISOS_V2',
    startSchemaImport: 'Start schema import',
    step2: '2. Data',
    step2Description: 'Catalogue / inventory',
    transferFile: 'Transfer file',
    dataset: 'Dataset name',
    datasetExample: 'e.g. KGS_Katalog, KGS_Inventar, ISOS_Katalog, ISOS_Inventar',
    importData: 'Import data',
  },
  validate: {
    title: 'INTERLIS validation',
    intro:
      'Checks a transfer file against its INTERLIS model — exactly the step a data recipient ' +
      'performs before accepting a delivery. You need neither Java nor a database seat for it: ' +
      'what is checked is the file, not the database.',
    file: 'Transfer file (.xtf, .itf, .xml)',
    previousUpload: 'Or a file you uploaded before',
    material: 'Or a course dataset',
    materialDescription:
      'The transfer files of the exercises, KGS and ISOS among them — useful as a reference for a valid file',
    forceModel: 'Force a model (optional)',
    forceModelDescription:
      'Normally leave this empty: ilivalidator reads the model from the file header. Only fill ' +
      'it in if that header is exactly what is wrong.',
    forceModelExample: 'e.g. KGS_PBC_V2_2',
    run: 'Validate',
    needSource:
      'Choose your own file (uploaded automatically) or a course dataset. To try it out, use ' +
      '**exercise_data/KGS_with_errors.xtf** — a file with deliberate mistakes.',
    history: 'Previous validations',
    colFile: 'File',
    colResult: 'Result',
    colErrors: 'Errors',
    colWarnings: 'Warnings',
    colTime: 'Time',
    colSeat: 'Seat',
    colPerson: 'Person',
    overviewTitle: 'Participant overview',
    overviewHint: 'The latest validation per person. Refreshes every 30 seconds.',
    overviewEmpty: 'No validations yet.',
    notRun: 'not run',
    valid: 'valid',
    invalid: 'invalid',
    running: 'Validation running …',
    queued: 'Queued …',
    toolRunning: 'ilivalidator is running …',
    failedTitle: 'The check could not be carried out',
    failedText:
      'This says nothing about your data — the tool itself did not complete. The raw log below ' +
      'shows why.',
    showRaw: 'Show raw log',
    hideRaw: 'Hide raw log',
    conform: 'File conforms to the model',
    notConform: 'File does not conform to the model',
    model: 'Model',
    errors: 'Errors',
    warnings: 'Warnings',
    infos: 'Notes',
    noFindings: 'No findings. The file can be handed to a recipient as it is.',
    severity: {
      error: 'Error',
      warning: 'Warning',
      info: 'Note',
    },
    explanation: 'Explanation',
    hintLanguageNote: 'The explanations are written by the instructors and are in German.',
    colLine: 'Line',
    colClass: 'Class',
    colObject: 'Object (TID)',
    colMessage: 'Message',
    moreOccurrences: (n: number) =>
      `${n} further occurrences of the same problem are not listed individually.`,
  },
  data: {
    title: 'Data & map',
    intro:
      'All tables in your own schemas. Queries run with your own database role — you see exactly ' +
      'what you would see in QGIS.',
    layers: 'Layers',
    noTables: 'No tables yet. Import some data first.',
    pickLayer: 'Choose a layer from the list.',
    tabMap: 'Map',
    tabRows: 'Attributes',
    tabSql: 'SQL',
    loadingGeometries: 'Loading geometries …',
    featureCount: (n: string) => `${n} features (max. 5000), reprojected to WGS 84.`,
    noBasemap: 'Basemap © OpenStreetMap contributors.',
    sqlLabel: 'SQL (read-only)',
    sqlDescription: 'Runs with your own role in a read-only transaction.',
    run: 'Run',
    rowCount: (n: string, truncated: boolean) => `${n} rows${truncated ? ' (truncated)' : ''}`,
    noRows: 'No rows.',
  },
  csv: {
    title: 'CSV viewer',
    intro:
      'Filter and sort a table and plot two columns against each other. CSV is the lowest common ' +
      'denominator of data exchange: every system writes it, none describes it. The column types ' +
      'below are **guessed** — exactly the work a receiving system has to do when no model comes ' +
      'with the data.',
    file: 'CSV file',
    fileDescription: 'The file stays in your browser — it is not uploaded to the server.',
    rows: (n: string) => `${n} rows`,
    columns: (n: number) => `${n} columns`,
    numeric: (n: number) => `${n} numeric`,
    afterFilter: (n: string) => `${n} after filtering`,
    parseProblem: 'The file could not be read cleanly',
    parseLine: (row: number, message: string) => `Line ${row}: ${message}`,
    chart: 'Chart',
    chartHint: 'Shows the filtered rows — the table filters apply here directly.',
    xAxis: 'X axis',
    yAxis: 'Y axis',
    yNotNeeded: 'not needed for counts',
    aggregation: 'Summary',
    aggNone: 'Every row',
    aggSum: 'Sum per category',
    aggMean: 'Mean per category',
    aggCount: 'Count per category',
    bar: 'Bars',
    line: 'Line',
    truncated: (shown: number, total: string) =>
      `Showing ${shown} of ${total} values. More marks would no longer be readable — narrow the ` +
      'selection with the column filters or summarise by category.',
    skipped: (n: string) => `${n} rows without a usable number were skipped.`,
    countLabel: 'Count',
    sumSuffix: ' (sum)',
    meanSuffix: ' (mean)',
    table: 'Table',
    resetFilters: 'Reset filters',
    downloadFiltered: 'Download filtered',
    downloadPrefix: 'filtered_',
    defaultFileName: 'data.csv',
    filterPlaceholder: 'filter …',
    noMatch: 'No rows match these filters.',
    range: (from: number, to: number, total: string) => `Rows ${from}–${to} of ${total}`,
  },
  chart: {
    empty: 'Nothing to plot — choose a numeric column for the Y axis.',
    aria: (type: 'line' | 'bar', y: string, x: string) =>
      `${type === 'line' ? 'Line chart' : 'Bar chart'}: ${y} by ${x}`,
    emptyLabel: '(empty)',
  },
  linked: {
    title: 'Linked Open Data (SPARQL)',
    intro:
      'RDF makes interoperability tangible at the semantic level: you query **concepts** ' +
      '("municipality of Switzerland", "population"), not the tables of a particular database ' +
      'schema. You query the real Wikidata knowledge graph, your own RDF, and the **platform\'s ' +
      'knowledge graph**: the federal inventories KGS and ISOS from the course database, once ' +
      'virtually over PostGIS and once as a triple store.',
    tabWikidata: 'Wikidata',
    tabOwn: 'Own data (RDF/Turtle)',
    tabGraph: 'Knowledge graph (PostGIS)',
    tabStore: 'Triple store',
    graphIntro:
      'A **virtual knowledge graph**: Ontop translates every SPARQL query into SQL on the course ' +
      'database (PostGIS). The data stay in the tables ili2pg generated from the federal models ' +
      'KGS_PBC_V2_2 and ISOS_V2; a small ontology and a mapping say what the columns mean. ' +
      'GeoSPARQL filters such as geof:sfWithin become PostGIS functions that use the spatial index.',
    storeIntro:
      'The same graph, **materialised**: Ontop wrote out every triple once, Apache Jena Fuseki holds ' +
      'them in memory and evaluates GeoSPARQL itself. Same query, same answer — compare the response ' +
      'times, above all for the spatial join (example 4).',
    graphPrefixes:
      'Predefined prefixes: kg:, res:, voc:, geo:, geof:, uom:, skos:, rdf:, rdfs:, owl:, xsd:, ch: ' +
      '— your own PREFIX lines take precedence. SELECT and ASK only.',
    graphExample: 'Load an example query',
    answeredIn: (ms: number) => `Answered in ${ms} ms`,
    example: 'Load an example query (Exercise O.3)',
    openWikidata: 'Open the Wikidata Query Service ↗',
    sparql: 'SPARQL',
    wikidataHint:
      'Wikidata already declares all prefixes (wd:, wdt:, wikibase:, bd:, geo:) — no PREFIX needed.',
    run: 'Run query',
    serverNote:
      'Runs via the server, not from your browser — your IP address never reaches Wikidata.',
    ownIntro:
      'Paste RDF in Turtle format (e.g. your translation of the INTERLIS model from Exercise ' +
      'O.2) and query it with SPARQL. Everything runs on the server, with no external service — ' +
      'federated SERVICE queries are not possible here.',
    turtle: 'RDF (Turtle)',
    rows: (n: number) => `${n} rows`,
    truncated: 'truncated',
    withCoord: (n: number) => `${n} with coordinate`,
    result: (b: boolean) => `Result: ${b ? 'true' : 'false'}`,
    noHits: 'No results.',
    noBasemap: 'Basemap © OpenStreetMap contributors.',
  },
  ogc: {
    title: 'OGC web services',
    intro:
      'Interoperability through **interfaces** rather than through files: the data set does not ' +
      'travel to the recipient — the recipient asks the service, and asks every service with the ' +
      'same grammar. On this page you talk to real services run by swisstopo, by cantons and by ' +
      'the German BKG: you read their self-description, put layers on an OpenStreetMap map, and ' +
      'see for every view the request your browser makes for it.',
    family: {
      wms: {
        title: 'WMS — Web Map Service',
        text:
          'The **server draws** the map and returns an image (`GetMap`). Free choice of extent, ' +
          'coordinate system and style; every request is rendered anew. Individual objects can be ' +
          'queried with `GetFeatureInfo`.',
      },
      wmts: {
        title: 'WMTS — Web Map Tile Service',
        text:
          'The server delivers **pre-rendered tiles** from a fixed grid (`GetTile`). Fast and ' +
          'cacheable — but only in the zoom levels, grids and styles that already exist.',
      },
      wfs: {
        title: 'WFS — Web Feature Service',
        text:
          'The server delivers the **features themselves** with their attributes (`GetFeature`), ' +
          'and their schema on request (`DescribeFeatureType`). You can compute with that: you ' +
          'get geometry, not pixels.',
      },
      wcs: {
        title: 'WCS — Web Coverage Service',
        text:
          'The server delivers the **measured values** of a raster (`GetCoverage`) — elevations in ' +
          'metres instead of a coloured picture. How to portray them is then your decision.',
      },
    },
    grammar:
      'The shared grammar: `?SERVICE=…&VERSION=…&REQUEST=…`, plus the parameters of the operation ' +
      'itself. Every service describes itself through `REQUEST=GetCapabilities` — which is why ' +
      'every exploration starts there.',
    tabExplore: 'Explore services',
    tabBuilder: 'Build a WMS request',
    services: {
      chWms: {
        label: 'swisstopo WMS · geo.admin.ch',
        text: 'Federal geodata as map images — over a thousand layers, including the KGS inventory.',
      },
      chWmts: {
        label: 'swisstopo WMTS · geo.admin.ch',
        text: 'The same maps as pre-rendered tiles, including time series (dimension "Time").',
      },
      avWms: {
        label: 'Cadastral surveying WMS · geodienste.ch',
        text: 'Switzerland-wide cadastral surveying, aggregated, as a map image.',
      },
      zhWfs: {
        label: 'Canton of Zurich WFS (OGD) · maps.zh.ch',
        text: 'More than 500 feature types as vector data, with GeoJSON output and attributes.',
      },
      avWfs: {
        label: 'Cadastral surveying WFS · geodienste.ch',
        text: 'The same cadastral data as features: land cover, real estate, building addresses.',
      },
      bkgWcs: {
        label: 'Elevation model WCS · BKG (Germany)',
        text: 'The DGM200 terrain model as a coverage: elevation values in metres, not a picture.',
      },
      osmWms: {
        label: 'OpenStreetMap as a WMS · terrestris',
        text: 'The same OSM data that lies underneath as tiles here — served as a classic WMS.',
      },
    },
    step1: '1 · Choose a service',
    service: 'Service',
    serviceOwn: 'Own URL …',
    ownUrl: 'URL of an OGC service',
    ownKind: 'Service type',
    allowedHosts: (hosts: string) => `Permitted servers: ${hosts}`,
    request: 'This request goes to the service',
    send: 'Send GetCapabilities',
    openRaw: 'Open the original ↗',
    proxyNote:
      'XML and GeoJSON responses are fetched for you by the server (the services do not allow ' +
      'direct browser access); map images and tiles are loaded by your browser itself.',
    step2: '2 · Read the answer',
    meta: {
      version: 'Version',
      provider: 'Provider',
      layers: 'Layers',
      formats: 'Image formats',
      infoFormats: 'GetFeatureInfo formats',
      crs: 'Coordinate systems',
      outputFormats: 'Output formats',
      coverages: 'Coverages',
      fees: 'Terms of use',
    },
    fetched: (size: string, ms: number) => `${size} in ${ms} ms`,
    cached: 'from the cache',
    showXml: 'Show the raw XML',
    hideXml: 'Hide the raw XML',
    xmlTruncated: (lines: number) => `Truncated to the first ${lines} lines.`,
    search: 'Search the layers',
    shown: (shown: number, total: number) => `${shown} of ${total} shown`,
    step3: '3 · Use a layer',
    pickLayer: 'Pick a layer from the list.',
    identifier: 'Name (machine-readable)',
    opacity: 'Opacity',
    style: 'Style',
    format: 'Format',
    zoomToLayer: 'Zoom to its extent',
    legend: 'Legend',
    queryableHint: 'Click on the map to send a `GetFeatureInfo` for that spot.',
    notQueryable: 'This layer answers no GetFeatureInfo (`queryable=0`).',
    currentRequest: 'The request for the current map view',
    tileTemplate: 'Tile template the map fills in',
    tileMath: (z: number, x: number, y: number) =>
      `At zoom level ${z} the map centre falls into tile x=${x}, y=${y}.`,
    openTile: 'Open that single tile ↗',
    infoResult: 'Answer to GetFeatureInfo',
    infoEmpty: 'The service returns no feature at this spot.',
    infoPending: 'GetFeatureInfo running …',
    wmtsNoGrid:
      'This layer is not offered in the EPSG:3857 grid. A WMTS is bound to its tile matrix sets — ' +
      'that is exactly the price of its speed. Pick another layer, or the same data set through ' +
      'the WMS.',
    dimensionLabel: (name: string) => `Dimension "${name}"`,
    describe: 'DescribeFeatureType',
    attributes: 'Attributes according to the schema',
    colAttribute: 'Attribute',
    colType: 'Type',
    colOptional: 'optional',
    loadFeatures: 'GetFeature for the map extent',
    maxFeatures: 'At most',
    swapAxes: 'Write the BBOX in longitude/latitude order',
    swapAxesHint:
      'The BBOX carries its coordinate system as `urn:ogc:def:crs:EPSG::4326` — and that means ' +
      '**latitude first**. Write the same numbers in the familiar order and a conforming service ' +
      'answers with zero features.',
    featureCount: (n: number) => `${n} features loaded`,
    featuresEmpty:
      'Zero features. Either there is nothing here, or the axis order of the BBOX is wrong.',
    noJsonOutput:
      'This service offers no GeoJSON. The features arrive as GML — you can look at the raw ' +
      'response below, but not draw it on the map.',
    swapDetected:
      'The service delivered latitude and longitude the other way round; the order was corrected ' +
      'for the map.',
    attributeTable: 'Attributes of the loaded features',
    downloadGeojson: 'Download the GeoJSON',
    geojsonFileName: 'wfs-features.geojson',
    describeCoverage: 'DescribeCoverage',
    coverageCrs: 'Coordinate system',
    coverageGrid: 'Grid',
    coverageResolution: 'Cell size',
    coverageExtent: 'Extent',
    subset: 'Subset (in the units of the service)',
    getCoverage: 'GetCoverage — fetch the values',
    coverageValues: (rows: number, cols: number) => `${rows} × ${cols} values`,
    coverageStats: (min: string, max: string, mean: string) =>
      `lowest ${min}, highest ${max}, mean ${mean}`,
    coverageHint:
      'This is the difference from a WMS: you receive **numbers**, not a picture. The colour ramp ' +
      'below is a decision of this page, not of the service — with a WMS the server makes it.',
    coverageValueAt: (value: string) => `Value: ${value}`,
    downloadTiff: 'The same subset as a GeoTIFF ↗',
    builder: {
      intro:
        'Here you build a `GetMap` request by hand. Change a parameter and see what the service ' +
        'makes of it — including when it understands something other than you meant.',
      preset: 'Load an example',
      presets: {
        lv95: 'Correct: LV95 (EPSG:2056), WMS 1.3.0',
        latLon: 'EPSG:4326 in 1.3.0 — latitude first (correct)',
        lonLat: 'EPSG:4326 in 1.3.0 — longitude first (wrong)',
        oneOneOne: 'WMS 1.1.1 with SRS=EPSG:4326 (longitude first, correct)',
        distorted: 'WIDTH/HEIGHT do not match the BBOX',
        unknownLayer: 'Unknown layer → ServiceException',
        composite: 'Two layers in one request',
      },
      url: 'GetMap URL',
      apply: 'Send the request',
      parameters: 'Parameters',
      colParameter: 'Parameter',
      colValue: 'Value',
      preview: "The service's answer",
      interpreted: (west: string, south: string, east: string, north: string) =>
        `The service reads this box as longitude ${west}–${east}, latitude ${south}–${north}.`,
      latFirstNote:
        'In WMS **1.3.0**, `EPSG:4326` follows the axis order of the EPSG definition: latitude ' +
        'first. In 1.1.1 (`SRS=`) longitude comes first. The same four numbers therefore denote ' +
        'two different boxes depending on the version.',
      unknownCrs:
        'This page cannot place that coordinate system on the map. The image on the right is ' +
        "still the service's real answer.",
      aspectWarning: (factor: string) =>
        `The aspect ratio of the BBOX and of the image size differ by a factor of ${factor} — the ` +
        'service returns a distorted image. A WMS does not check this; it draws what you ask for.',
      loadFailed:
        'The browser could not display the answer as an image. That is the usual case for an ' +
        'error: the service answers with XML, not with a picture.',
      diagnose: 'Look at the answer as text',
      diagnosing: 'Fetching …',
      response: 'Answer',
      binaryResponse: (type: string, size: string) => `${type}, ${size} — an image after all.`,
      openImage: 'Open the image in a new tab ↗',
    },
    errors: {
      notAllowed:
        'This URL is not fetched. Only the listed servers are permitted, each over https, without ' +
        'a port and without credentials.',
      tooLarge:
        'The answer is too large. Narrow the request — a smaller extent, a smaller COUNT.',
      unreachable: 'The service is not reachable right now. Try again in a moment.',
      rateLimited: 'Too many requests in a short time. Please wait a moment.',
      notADocument: (type: string) =>
        `The answer is not a readable document but ${type}. Check REQUEST and FORMAT.`,
      notFeatures:
        'The answer is JSON, but not a feature collection (no `features` array). ' +
        'Check TYPENAMES and OUTPUTFORMAT.',
      badXml: 'The answer could not be read as XML.',
      serviceException: 'The service returned an error',
    },
  },
  admin: {
    title: 'Courses',
    newCourse: 'New course',
    closed: 'closed',
    summary: (claimed: number, total: number, schemas: string) =>
      `${claimed}/${total} seats taken · Schemas: ${schemas}`,
    credentialsCsv: 'Credentials (CSV)',
    seats: 'Seats',
    delete: 'Delete',
    confirmDelete: (code: string) =>
      `Permanently delete course ${code} with all its schemas, roles and data?`,
    colNo: 'No.',
    colRole: 'Role',
    colClaimedBy: 'Claimed by',
    free: 'free',
    resetPassword: 'New password',
    confirmReset: (role: string) =>
      `Set a new database password for ${role}? The current credentials stop working immediately.`,
    createTitle: 'Create a new course',
    createIntro:
      'Creates the group role, login roles and schemas in the course database. The roles expire ' +
      'automatically (course end + grace period).',
    code: 'Course code',
    codeDescription: 'Lower case; also used as the role name',
    courseTitle: 'Title',
    seatCount: 'Seats',
    seatPad: 'Digits in the number',
    seatPadDescription: '2 → iat26_01',
    suffixes: 'Schema suffixes',
    suffixesDescription:
      'One schema per suffix is created for every seat. Courses that run at the same time need different suffixes.',
    startsOn: 'Start',
    endsOn: 'End',
    graceDays: 'Grace days',
    graceDaysDescription: 'Days after the course ends during which access still works',
    enrollmentKey: 'Enrolment key',
    enrollmentKeyDescription:
      'Participants need it to register. Leave empty to disable self-registration.',
    create: 'Create course',
    edit: 'Edit',
    editTitle: (code: string) => `Edit course ${code}`,
    editIntro:
      'Start, end and grace period decide when the seat credentials are valid and when the ' +
      'database can be reached from outside: from the first course day up to and including the ' +
      'last day of the grace period. A change applies to every seat at once.',
    accessWindow: (from: string, until: string) =>
      `Database reachable from outside: ${from} up to and including ${until}`,
    isOpen: 'Registration open',
    isOpenDescription: 'When off, no new seats can be claimed; existing access stays.',
    newEnrollmentKey: 'New enrollment key',
    newEnrollmentKeyDescription: 'Leave empty to keep the current one.',
    removeEnrollmentKey: 'Remove the enrollment key — no more self-registration',
    save: 'Save',
  },
  account: {
    title: 'Account',
    signedInAs: (email: string) => `Signed in as ${email}`,
    changePassword: 'Change password',
    currentPassword: 'Current password',
    newPassword: 'New password',
    repeatPassword: 'Repeat new password',
    mismatch: 'The passwords do not match',
    changed: 'Password changed. Your current session stays valid.',
    myData: 'My data',
    myDataText:
      'You can download all data stored about you or delete your account at any time (Art. 15 ' +
      'and Art. 17 GDPR, Art. 25 and Art. 32 revFADP).',
    export: 'Export data (JSON)',
    changeConsent: 'Change cookie consent',
    deleteTitle: 'Delete account',
    deleteIntro: 'Deleting your account does the following:',
    deleteItems: [
      'Your account, uploads and job logs are removed.',
      'Your course seat is released and its database password is reset immediately — your ' +
        'current credentials stop working.',
      'The data in your course schemas remains until the course is deleted.',
    ],
    deleteConfirm: 'Delete your account permanently? This cannot be undone.',
    deleteButton: 'Delete account',
  },
  notFound: {
    title: 'Page not found',
    back: 'Go to the overview',
  },
  transform: transformEn,
  mddtwr: mddtwrEn,
  diagram: {
    title: 'Model diagram (UML)',
    intro:
      'Turns an INTERLIS model (.ili) into a UML class diagram. The model is compiled to its ' +
      'metamodel (IMD16) with ili2c and drawn with ili2py — the same structure you sketch by ' +
      'hand when modelling (Exercise B).',
    upload: 'Upload your own model (.ili)',
    material: 'Or a bundled model',
    modelsFilter: 'Only draw these models (optional)',
    modelsFilterHint:
      'Comma-separated, e.g. Ilitown. Left empty: the models the file declares — without the ' +
      'models it imports and without the classes of INTERLIS itself. Name an imported model to draw it too.',
    run: 'Generate diagram',
    running: 'Generating the diagram …',
    empty: 'Choose a model (.ili) and generate the diagram.',
    renderError: 'The diagram could not be rendered.',
    download: 'Download mermaid source',
    exportAs: (format: string) => `Export as ${format}`,
    exportHint:
      'The export is drawn in the light theme on a white background: SVG and PDF stay sharp at ' +
      'any size, PNG is rendered at three times the screen size.',
    exportFailed: 'The export failed.',
    showSource: 'Show source',
    hideSource: 'Hide source',
  },
  footer: {
    copyright: (year: number) => `Software © ${year} Joram Schito · Source code under the`,
    licenseLink: 'MIT licence',
    disclaimer:
      'This platform is provided for teaching purposes with no warranty of any kind: no ' +
      'assurance of correctness, completeness or availability, and no liability for damage or ' +
      'data loss arising from its use. Use is at your own risk. Save any work you want to keep ' +
      'yourself.',
  },
  api: {
    invalidLogin: 'Incorrect email or password.',
    accountDisabled: 'This account is disabled.',
    unknownCourse: 'Unknown course, or registration is closed.',
    invalidEnrollmentKey: 'The enrolment key is incorrect.',
    emailTaken: 'This email address is already registered.',
    wrongCurrentPassword: 'The current password is incorrect.',
    courseExists: 'Course {0} already exists.',
    courseNotFound: 'Course not found or closed.',
    seatNotFound: 'Seat not found.',
    noFreeSeats: 'There are no free seats left in this course.',
    sessionExpired: 'Your session has expired. Please sign in again.',
    forbidden: 'You do not have permission to do that.',
    fileTooLarge: 'The file exceeds the {0} MB limit.',
    fileTooLargeGeneric: 'The file is too large.',
    unsupportedFormat: 'This target format is not supported.',
    uploadNotFound: 'Upload not found — it may have been deleted after the retention period.',
    chooseSource: 'Choose an uploaded file or a course dataset.',
    notTransferFile: 'Only INTERLIS transfer files (.xtf, .itf, .xml) can be validated.',
    materialNotFound: 'Course dataset not found.',
    validationRateLimit: 'More than {0} validations per hour. Please wait a moment.',
    rateLimited: 'Too many attempts. Please wait a moment.',
    validationNotFound: 'Validation not found.',
    jobNotFound: 'Job not found.',
    noOutput: 'This job has no result.',
    outputExpired: 'The result was deleted after the retention period.',
    seatRequired: 'Claim a course seat first — the data views work on your own schemas.',
    notYourSchema: 'That is not one of your schemas.',
    noSuchGeometryColumn: 'This table has no such geometry column.',
    noGeometryColumn: 'This table has no geometry column.',
    serverUnavailable: 'The server cannot be reached right now. Please try again in a moment.',
  },
}
