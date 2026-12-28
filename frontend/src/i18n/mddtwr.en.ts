import type { MddtwrMessages } from './mddtwr.de'

/** English text of the "Full MDDTWR" page; typed against the German source. */
export const mddtwrEn: MddtwrMessages = {
  title: 'Full MDDTWR',
  intro:
    'The whole chain of the model-driven data transfer with restructuring: a dataset in an ordinary ' +
    'GIS format is carried over into another model by way of INTERLIS and written out as a GIS format ' +
    'again. The middle is the semantic transformation (UMLT); before and after it stands a one-to-one ' +
    'processor that only renames and drops.',
  chain: {
    original: 'original data (GIS format)',
    readIn: 'one-to-one processor (reading)',
    transfer: 'transfer file',
    check: 'check',
    transformation: 'semantic transformation',
    writeOut: 'one-to-one processor (writing)',
    output: 'result (GIS format)',
  },
  provide: {
    title: 'You provide four things',
    original:
      'the original dataset — a GIS file: GeoPackage, GeoJSON, FlatGeobuf, CSV, KML, GML, DXF, GPX, ' +
      'or a shapefile as a ZIP (all its parts .shp, .shx, .dbf, .prj together);',
    sourceModel:
      'the source model (.ili) — it describes the original dataset. Writing it is step 3 of the MDDTWR: ' +
      'what the model does not describe is lost when the data are read;',
    targetModel: 'the target model (.ili) — it describes what the data should look like in the end;',
    mapping:
      'the mapping rules (UMLT, a *.ilit file) — how the source model becomes the target model. They are ' +
      'written and checked on the page "Semantic transformation"; here they are executed.',
    boundary:
      'The one-to-one processor does not compute: it assigns layers to classes and fields to attributes, ' +
      'fits values to the attribute type and drops the rest. Anything beyond that — composing, converting, ' +
      'splitting, building surfaces — belongs in the mapping rules.',
  },
  example: 'Start from an example',
  examplePlaceholder: 'Choose an example (optional)',
  exampleHint: 'Fills in every field below.',
  original: 'Original dataset',
  originalUpload: 'Upload a GIS file or a zipped shapefile',
  originalFromExample: (name: string) => `From the example: ${name}`,
  sourceModel: 'Source model (.ili)',
  targetModel: 'Target model (.ili)',
  uploadModel: '… or upload your own model',
  chooseCourseFile: 'Choose a course file',
  mapping: 'Mapping rules (UMLT)',
  mappingHint: 'Paste the text of a *.ilit file, or load the file.',
  mappingUpload: 'Load a *.ilit file',
  rules: 'Import rules (optional)',
  rulesHint:
    'Only needed where the names differ. One per line: "layer -> Class", "layer.field -> attribute" or ' +
    '"layer.geometry -> attribute". Equal names (ignoring case) are matched by themselves.',
  format: 'Output format',
  srs: 'Coordinate reference system (EPSG)',
  srsHint: 'Coordinates are not reprojected; the model decides whether they fit.',
  run: 'Run the whole chain',
  missing: 'Still missing: ',
  missingNames: {
    original: 'original dataset',
    sourceModel: 'source model',
    targetModel: 'target model',
    mapping: 'mapping rules',
  },
  stages: {
    import: 'Read the original data and write them as INTERLIS',
    importTools: 'ogr2ogr · ili2gpkg · ilivalidator',
    setup: 'Compile the models, load the transfer file',
    setupTools: 'ili2c · ili2gpkg',
    check: 'Check the mapping rules',
    checkTools: 'UMLT against both models',
    transform: 'Transform (DoTransform)',
    transformTools: 'UMLT · ili2gpkg · ilivalidator',
    export: 'Write the result in the output format',
    exportTools: 'ogr2ogr',
  },
  status: {
    waiting: 'waiting',
    running: 'running …',
    done: 'done',
    failed: 'failed',
    stopped: 'not run',
  },
  importReport: {
    layer: 'Layer',
    cls: 'Class',
    objects: 'Objects',
    fields: 'assigned',
    ignored: (n: number) => `${n} fields dropped`,
    unfilled: 'without a value',
    notLoaded: 'not loaded',
    problems: 'Values that did not fit',
    ruleErrors: 'Import rules that were not understood',
    verdict: (model: string) => `Transfer file checked against the source model ${model}`,
    download: 'Download the transfer file',
  },
  checkFailed: 'The mapping rules contain errors — the chain stops here.',
  exportDone: 'Done. The result in the chosen format:',
  downloadExport: 'Download the result (ZIP)',
  log: 'Log',
  openInTransform:
    'On the page "Semantic transformation" the mapping rules can be edited as a diagram and checked ' +
    'step by step.',
}
