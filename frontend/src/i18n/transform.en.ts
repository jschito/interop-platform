import type { TransformMessages } from './transform.de'

/** English text of the "Semantic transformation" page; typed against the German source. */
export const transformEn: TransformMessages = {
  title: 'Semantic transformation (UMLT · mdWFS)',
  intro:
    'Element E of the model-driven data transfer with restructuring: data written against a ' +
    'source model are carried over into a different model. How, you describe at the level of ' +
    'the models — as mapping rules in UMLT. Executing and checking them is automatic.',
  chain: {
    sourceFile: 'source data, standard format',
    processor: 'one-to-one processor',
    transformation: 'semantic transformation',
    targetFile: 'target data, standard format',
    check: 'check against the target model',
    note:
      'The compiler ili2c translates both models; from that the one-to-one processor derives ' +
      'everything on both sides. Only the middle is written by hand.',
  },
  steps: {
    setup: 'Models and data',
    setupHint: 'compiler · one-to-one processor',
    mapping: 'Mapping',
    mappingHint: 'UMLT',
    result: 'Result',
    resultHint: 'DoTransform · check',
  },
  setup: {
    example: 'Start from an example',
    exampleHint: 'Fills in the three fields below. Your own files work just as well.',
    examplePlaceholder: 'Choose an example (optional)',
    filesTitle: 'The three files you need',
    filesSourceModel:
      'Source model — the INTERLIS model (.ili) that describes the data you have.',
    filesSourceData:
      'Source data — a transfer file (XTF or ITF) written against exactly that source model. ' +
      'It is only read, never changed.',
    filesTargetModel:
      'Target model — the INTERLIS model (.ili) that describes what the data should look like. ' +
      'There are no data for it yet; they are what the transformation produces.',
    filesRule:
      'The transfer file must name the same model in its header (HEADERSECTION · MODELS) as the ' +
      'source model you chose. Otherwise loading stops with the message from ili2gpkg.',
    sourceModel: 'Source model (.ili)',
    sourceData: 'Source data (XTF / ITF)',
    targetModel: 'Target model (.ili)',
    uploadModel: '… or upload your own model',
    uploadData: '… or upload your own transfer file',
    chooseCourseFile: 'Choose a course file',
    srs: 'Coordinate reference system (EPSG)',
    srsHint: 'INTERLIS coordinate domains name no EPSG code. 2056 = LV95.',
    run: 'Compile the models and load the data',
    next: 'Continue to the mapping',
    loaded: 'Source objects loaded',
    compiled:
      'Both models were compiled with ili2c; ili2gpkg derived the tables of the working store ' +
      'from the compiled source model and read the transfer file one-to-one.',
  },
  mapping: {
    needSetup: 'First choose two models and a dataset in the step "Models and data".',
    errors: (n) => `${n} error${n === 1 ? '' : 's'}`,
    noErrors: 'no errors',
    warnings: (n) => `${n} warning${n === 1 ? '' : 's'}`,
    mandatoryMissing: (n) => `${n} mandatory attribute${n === 1 ? '' : 's'} without a rule`,
    unread: (n, total) => `${n} of ${total} source attributes unused`,
    loadSolution: 'Load the solution',
    loadExample: 'Load the example mapping',
    tabDiagram: 'Diagram',
    tabText: 'UMLT text (HUTN)',
    tabXmi: 'XMI',
    tabService: 'Service (mdWFS)',
    tabFunctions: 'Functions',
    textOnly:
      'This mapping is valid UMLT but cannot be shown as a diagram: an action uses the same pin ' +
      'under two names. Edit it in the tab "UMLT text".',
    textHint:
      'The same mapping in the textual notation of UMLT (a *.ilit file). The text follows the ' +
      'diagram; the other way round, apply your changes to the text with the button below.',
    howTitle: 'How to describe a transformation',
    how: [
      'The classes of the source model are on the left, those of the target model on the right. ' +
        'Every target class you want must get at least one rule — dashed classes are not produced.',
      'Drag a source attribute onto a target attribute. That becomes the rule ' +
        'target->attribute := source->attribute; where the types differ, the page suggests a function.',
      'Target attributes marked * are mandatory (MANDATORY). The result only validates once each ' +
        'of them has a rule; what is still missing is shown in red.',
      'The frame around a target class is a TRAFO_ACTION. The field "per …" in its header decides ' +
        'how many target objects are created: one per object of the source class chosen there.',
      'The pencil edits a rule: constants, functions, value maps for enumerations. The filter field ' +
        'of a source class selects only some of its objects with WHERE.',
    ],
    patternsTitle: 'Two patterns that are not obvious',
    patternArea:
      'A surface from boundary lines and a point: when the lines and the label point are in two ' +
      'classes, first drag an attribute of the class with the point (it decides "per …"), then the ' +
      'lines onto the surface. That becomes Topo.areabuilder(lines, point).',
    patternRole:
      'A relationship: drag the role of the source class (→ name) onto the role of the target ' +
      'class. The target object then refers to the object made from the linked source object.',
    viewsTitle: 'What am I looking at?',
    views: [
      'Diagram — the mapping to draw. Lines are mapping rules.',
      'UMLT text (HUTN) — the same mapping as text, as in the literature (a *.ilit file).',
      'XMI — the same mapping as XML. This is how it is handed to the service.',
      'Service (mdWFS) — the calls that carry out the transformation.',
    ],
    emptyCanvas:
      'No rule yet. Start with one target class: drag an attribute from the left onto an attribute ' +
      'of that class on the right. If there is an example mapping for these models, it can be ' +
      'loaded at the top right.',
    applyText: 'Check and apply the text',
    textDirty: 'The text has been changed and is not applied yet.',
    xmiHint:
      'The third representation of the same mapping. It is the only one that can be handed to a ' +
      'service: in the DoTransform request the mapping rules travel as XMI.',
    functionsHint:
      'A mapping rule may compute. Functions are declared in UMLT and have to be programmed into ' +
      'the transformation service — these are.',
    diagnostics: 'What comparing it with the two models shows',
    error: 'error',
    warning: 'warning',
    line: 'line',
  },
  run: {
    hasErrors: 'The mapping has errors and cannot be executed.',
    refused: 'The service refused the DoTransform request — its answer is in the tab "Service".',
    name: 'Name of the result',
    button: 'Transform (DoTransform)',
    nothingYet: 'No transformation has been run yet.',
    sent: (status) =>
      `The DoTransform request was sent (HTTP ${status}). The transformation runs as a job; ` +
      'afterwards an ordinary WFS serves the transformed data.',
    log: 'The tool chain, step by step',
    back: 'Back to the mapping',
  },
  canvas: {
    sourceModel: (name) => `Source model ${name}`,
    targetModel: (name) => `Target model ${name}`,
    notAPin: 'not used yet',
    objects: (n) => `${n} object${n === 1 ? '' : 's'}`,
    unsupported: 'As a target class: writing into a class hierarchy (EXTENDS) is not supported.',
    wherePlaceholder: (pin) => `WHERE … e.g. ${pin}->attribute > 0`,
    whereLabel: (cls) => `Selection of the objects of ${cls}`,
    pickSource: (cls, name) => `Pick up ${cls}.${name} as the source`,
    mandatoryMissing: 'mandatory — no rule',
    noRule: '—',
    editRule: (name) => `Edit the rule for ${name}`,
    removeRule: (name) => `Remove the rule for ${name}`,
    notProduced: 'not created',
    classMenu: (cls) => `Options for ${cls}`,
    createTogether: 'Create together with …',
    mergeInto: (action) => `move into ${action}`,
    ownAction: 'a TRAFO_ACTION of its own',
    runsPer: 'The action runs once per object of this class',
    perObject: 'per',
    legendCopy: 'value is copied unchanged',
    legendComputed: 'value is computed (function, value map)',
    cancelPick: (name) => `Drop "${name}" (Esc)`,
    clear: 'Remove all rules',
  },
  rule: {
    expression: 'Mapping rule',
    expressionHint:
      'A source attribute (inputPin->attribute), a constant ("text", 12.5, #enumValue) or a ' +
      'function of these.',
    roleHint:
      'A role refers to an object: the target object that was made from the given source object ' +
      '(inputPin->role), or an output pin of the same action.',
    constant: 'Fixed value:',
    sourceAttributes: 'Insert a source attribute',
    functions: 'Insert a function',
    pickFunction: 'Choose a function',
    insert: 'Insert',
    origin: {
      literature: 'from the literature',
      lecture: 'spelling of the lecture',
      platform: 'addition of the platform',
    },
    createMap: (name) => `Create the value map ${name}`,
    mapHint: 'On the left the value in the source model, on the right the value in the target model.',
    mapKey: 'Value in the source model',
    mapValue: 'Value in the target model',
    removeEntry: 'Remove the entry',
    addEntry: 'Add an entry',
    remove: 'Remove the rule',
    cancel: 'Cancel',
    save: 'Apply',
  },
  report: {
    notValidated: 'The validation could not be run.',
    valid: 'The data conform to the model.',
    invalid: (n) => `Not conforming: ${n} error${n === 1 ? '' : 's'}.`,
    warnings: (n) => `${n} warning${n === 1 ? '' : 's'}`,
    objects: 'objects',
    targetVerdict: (model) => `Result checked against the target model ${model}`,
    sourceVerdict: (model) => `Source data checked against the source model ${model}`,
    sourceObjects: 'source objects read',
    notTransferred: 'of these not transferred',
    targetObjects: 'target objects written',
    problems: 'values that did not fit',
    downloads: 'Download the result',
    file: {
      'target.xtf': 'Target data (XTF)',
      'target.itf': 'Target data (ITF)',
      'target.gml': 'INTERLIS-GML',
      'target.gpkg': 'GeoPackage',
      'mapping.ilit': 'Mapping (UMLT)',
      'mapping.xmi': 'Mapping (XMI)',
      'validation.log': 'Validation log',
      'report.json': 'Report (JSON)',
    },
    gmlNote:
      'XTF and INTERLIS-GML (eCH-0118) are two encodings of the same result; ili2gpkg derives ' +
      'both from the target model. The GeoPackage is the working store itself and opens ' +
      'directly in QGIS.',
    tabWhat: 'What happened',
    tabLoss: 'Complete? Reversible?',
    tabMap: 'Before / after',
    tabService: 'Service (mdWFS · WFS)',
    tabLineage: 'Lineage',
    runs: 'runs',
    created: 'created',
    join: {
      role: 'through role',
      virtual: 'through virtual association',
      set: 'as a whole',
    },
    runsPer: (n, cls) => `${n} × ${cls}`,
    dropped: (n) => `${n} without a partner dropped (equijoin)`,
    links: 'links',
    linkHow: 'made by',
    howRule: 'mapping rule',
    howSameAction: 'creation together in one action',
    howSource: (name) => `association ${name} of the source model (carried over automatically)`,
    problemsTitle: 'The transformation ran — these values did not fit the target model',
    lossIntro:
      'A semantic transformation is in general neither complete nor reversible (Staub 2009). ' +
      'This is what that means for this particular mapping.',
    lostTitle: (n) => `In the source model, not transferred (${n})`,
    lostText:
      'No rule reads these attributes. What they hold cannot be recovered from the target data — ' +
      'the transformation is not reversible.',
    objectsLost: (lost, total, name) => `${lost} of ${total} objects of class ${name} were not transferred.`,
    missingTitle: (n) => `Asked for by the target model, not filled (${n})`,
    missingText:
      'There is no rule for these attributes. Mandatory ones (*) among them make the result ' +
      'invalid — the transformation is not complete.',
    classNotProduced: (name) => `Class ${name} is not created.`,
    lineageIntro: 'Which source objects each target object was made from.',
    targetObject: 'Target object',
    madeFrom: 'made from',
    lineageTruncated: 'The list is shortened.',
  },
  map: {
    empty: 'No geometries.',
    source: (name) => `Source data (${name})`,
    target: (name) => `Target data (${name})`,
    note: (srs) =>
      `Drawn in the coordinates of the data (EPSG:${srs}), without a basemap. Each picture comes ` +
      'from an ordinary WFS (GetFeature).',
  },
  service: {
    intro:
      'The same transformation as a sequence of service calls, as the mdWFS project describes ' +
      'it. Every call is really sent; the answer is shown as it arrives.',
    capsNote:
      'An mdWFS does not list feature types but conceptual models: the source model of its data ' +
      'and one target model per transformation carried out.',
    describeNote:
      'With OUTPUTFORMAT=XMI the service delivers the conceptual model itself — the basis on ' +
      'which a client defines the mapping rules. (Produced by ili2c.)',
    doTransformNote:
      'The request carries the source model, a reference to the target model and the mapping ' +
      'rules as XMI. The answer names the address of the new WFS.',
    noRequestYet: 'The request appears as soon as the mapping is free of errors.',
    wfsCapsNote:
      'The WFS that DoTransform created. It names the classes of the target model as feature ' +
      'types and says nothing about where the data came from.',
    wfsDescribeNote: 'The XML schema of a feature type, derived from the target model.',
    wfsFeatureNote: 'The transformed objects in GML — for any ordinary WFS client.',
    wfsLater: 'The calls to the result WFS appear here after the first transformation.',
    send: 'Send',
    failed: 'The call failed.',
  },
  viewer: {
    open: 'Show models',
    title: 'Source and target model',
    source: 'Source model',
    target: 'Target model',
    both: 'Side by side',
    loading: 'Loading …',
    failed: 'The model could not be loaded.',
    hint: 'Click a name to mark it in both models.',
  },
}
