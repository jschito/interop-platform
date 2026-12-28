/**
 * Texte der Seite «Vollständige MDDTWR»: die ganze Kette der modellbasierten
 * Datenübertragung mit Strukturumbau, von einem GIS-Format bis zu einem GIS-Format.
 */
export const mddtwrDe = {
  title: 'Vollständige MDDTWR',
  intro:
    'Die ganze Kette der modellbasierten Datenübertragung mit Strukturumbau: Ein Datensatz in ' +
    'einem gewöhnlichen GIS-Format wird über INTERLIS in ein anderes Modell überführt und wieder ' +
    'als GIS-Format ausgegeben. Die Mitte ist die semantische Transformation (UMLT); davor und ' +
    'danach steht je ein 1:1-Prozessor, der nur umbenennt und weglässt.',
  chain: {
    original: 'Originaldaten (GIS-Format)',
    readIn: '1:1-Prozessor (lesen)',
    transfer: 'Transferdatei',
    check: 'Prüfung',
    transformation: 'semantische Transformation',
    writeOut: '1:1-Prozessor (schreiben)',
    output: 'Ergebnis (GIS-Format)',
  },
  provide: {
    title: 'Sie liefern vier Dinge',
    original:
      'den Originaldatensatz — eine GIS-Datei: GeoPackage, GeoJSON, FlatGeobuf, CSV, KML, GML, DXF, ' +
      'GPX oder ein Shapefile als ZIP (alle Teildateien .shp, .shx, .dbf, .prj zusammen);',
    sourceModel:
      'das Quellmodell (.ili) — es beschreibt den Originaldatensatz. Das zu schreiben ist Schritt 3 ' +
      'der MDDTWR: Was das Modell nicht beschreibt, geht beim Lesen verloren;',
    targetModel: 'das Zielmodell (.ili) — es beschreibt, wie die Daten am Ende aussehen sollen;',
    mapping:
      'die Abbildungsregeln (UMLT, Datei *.ilit) — wie aus dem Quell- das Zielmodell wird. Schreiben ' +
      'und prüfen lassen sie sich auf der Seite «Semantische Transformation»; hier werden sie ausgeführt.',
    boundary:
      'Der 1:1-Prozessor rechnet nicht: Er ordnet Layer Klassen und Felder Attributen zu, passt Werte ' +
      'dem Attributtyp an und lässt den Rest weg. Alles, was darüber hinausgeht — zusammensetzen, ' +
      'umrechnen, aufteilen, Flächen bilden —, gehört in die Abbildungsregeln.',
  },
  example: 'Mit einem Beispiel beginnen',
  examplePlaceholder: 'Beispiel wählen (optional)',
  exampleHint: 'Füllt alle Felder unten aus.',
  original: 'Originaldatensatz',
  originalUpload: 'GIS-Datei oder Shapefile-ZIP hochladen',
  originalFromExample: (name: string) => `Aus dem Beispiel: ${name}`,
  sourceModel: 'Quellmodell (.ili)',
  targetModel: 'Zielmodell (.ili)',
  uploadModel: '… oder eigenes Modell hochladen',
  chooseCourseFile: 'Kursdatei wählen',
  mapping: 'Abbildungsregeln (UMLT)',
  mappingHint: 'Den Text einer *.ilit-Datei einfügen oder die Datei laden.',
  mappingUpload: '*.ilit-Datei laden',
  rules: 'Importregeln (optional)',
  rulesHint:
    'Nur nötig, wo die Namen nicht übereinstimmen. Pro Zeile «layer -> Klasse», «layer.feld -> attribut» ' +
    'oder «layer.geometry -> attribut». Gleiche Namen (ohne Gross-/Kleinschreibung) werden von selbst zugeordnet.',
  format: 'Ausgabeformat',
  srs: 'Koordinatenbezugssystem (EPSG)',
  srsHint: 'Die Koordinaten werden nicht umprojiziert; das Modell entscheidet, ob sie passen.',
  run: 'Ganze Kette ausführen',
  missing: 'Es fehlt noch: ',
  missingNames: {
    original: 'Originaldatensatz',
    sourceModel: 'Quellmodell',
    targetModel: 'Zielmodell',
    mapping: 'Abbildungsregeln',
  } as Record<string, string>,
  stages: {
    import: 'Originaldaten lesen und als INTERLIS schreiben',
    importTools: 'ogr2ogr · ili2gpkg · ilivalidator',
    setup: 'Modelle kompilieren, Transferdatei laden',
    setupTools: 'ili2c · ili2gpkg',
    check: 'Abbildungsregeln prüfen',
    checkTools: 'UMLT gegen beide Modelle',
    transform: 'Transformieren (DoTransform)',
    transformTools: 'UMLT · ili2gpkg · ilivalidator',
    export: 'Ergebnis ins Ausgabeformat schreiben',
    exportTools: 'ogr2ogr',
  },
  status: {
    waiting: 'wartet',
    running: 'läuft …',
    done: 'fertig',
    failed: 'fehlgeschlagen',
    stopped: 'nicht ausgeführt',
  } as Record<string, string>,
  importReport: {
    layer: 'Layer',
    cls: 'Klasse',
    objects: 'Objekte',
    fields: 'zugeordnet',
    ignored: (n: number) => `${n} Felder weggelassen`,
    unfilled: 'ohne Wert',
    notLoaded: 'nicht geladen',
    problems: 'Werte, die nicht passten',
    ruleErrors: 'Importregeln, die nicht verstanden wurden',
    verdict: (model: string) => `Transferdatei gegen das Quellmodell ${model} geprüft`,
    download: 'Transferdatei herunterladen',
  },
  checkFailed: 'Die Abbildungsregeln enthalten Fehler — die Kette hält hier an.',
  exportDone: 'Fertig. Das Ergebnis im gewählten Format:',
  downloadExport: 'Ergebnis herunterladen (ZIP)',
  log: 'Protokoll',
  openInTransform:
    'Die Abbildungsregeln lassen sich auf der Seite «Semantische Transformation» als Diagramm ' +
    'bearbeiten und Schritt für Schritt prüfen.',
}

export type MddtwrMessages = typeof mddtwrDe
