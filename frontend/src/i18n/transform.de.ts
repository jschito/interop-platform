/**
 * Texte der Seite «Semantische Transformation» (UMLT / mdWFS).
 *
 * Die Fachbegriffe bleiben englisch, wo sie in der Sprache UMLT Schlüsselwörter
 * sind (TRAFO_ACTION, IN, OUT, MAP, DoTransform): Was man hier anklickt, soll
 * man im Text der Abbildung und in der Literatur wiederfinden.
 */
export const transformDe = {
  title: 'Semantische Transformation (UMLT · mdWFS)',
  intro:
    'Element E der modellbasierten Datenübertragung mit Strukturumbau: Daten, die nach einem ' +
    'Quellmodell vorliegen, werden in ein anderes Modell überführt. Wie, beschreiben Sie auf ' +
    'der Ebene der Modelle — als Abbildungsregeln in UMLT. Ausgeführt und geprüft wird ' +
    'automatisch.',
  chain: {
    sourceFile: 'Quelldaten im Standardformat',
    processor: '1:1-Prozessor',
    transformation: 'semantische Transformation',
    targetFile: 'Zieldaten im Standardformat',
    check: 'Prüfung gegen das Zielmodell',
    note:
      'Der Compiler ili2c übersetzt beide Modelle; daraus leitet der 1:1-Prozessor auf beiden ' +
      'Seiten alles ab. Von Hand geschrieben wird nur die Mitte.',
  },
  steps: {
    setup: 'Modelle und Daten',
    setupHint: 'Compiler · 1:1-Prozessor',
    mapping: 'Abbildung',
    mappingHint: 'UMLT',
    result: 'Ergebnis',
    resultHint: 'DoTransform · Prüfung',
  },
  setup: {
    example: 'Mit einem Beispiel beginnen',
    exampleHint: 'Füllt die drei Felder unten aus. Eigene Dateien sind genauso möglich.',
    examplePlaceholder: 'Beispiel wählen (optional)',
    filesTitle: 'Welche drei Dateien gebraucht werden',
    filesSourceModel:
      'Quellmodell — das INTERLIS-Modell (.ili), das die Daten beschreibt, die Sie haben.',
    filesSourceData:
      'Quelldaten — eine Transferdatei (XTF oder ITF), geschrieben nach genau diesem Quellmodell. ' +
      'Sie wird nicht verändert, nur gelesen.',
    filesTargetModel:
      'Zielmodell — das INTERLIS-Modell (.ili), das beschreibt, wie die Daten aussehen sollen. ' +
      'Daten dazu gibt es noch keine; sie entstehen erst durch die Transformation.',
    filesRule:
      'Die Transferdatei muss im Kopf (HEADERSECTION · MODELS) denselben Modellnamen tragen wie das ' +
      'gewählte Quellmodell. Sonst bricht das Laden mit der Meldung von ili2gpkg ab.',
    sourceModel: 'Quellmodell (.ili)',
    sourceData: 'Quelldaten (XTF / ITF)',
    targetModel: 'Zielmodell (.ili)',
    uploadModel: '… oder eigenes Modell hochladen',
    uploadData: '… oder eigene Transferdatei hochladen',
    chooseCourseFile: 'Kursdatei wählen',
    srs: 'Koordinatenbezugssystem (EPSG)',
    srsHint: 'INTERLIS-Koordinatenbereiche nennen keine EPSG-Nummer. 2056 = LV95.',
    run: 'Modelle kompilieren und Daten laden',
    next: 'Weiter zur Abbildung',
    loaded: 'Geladene Quellobjekte',
    compiled:
      'Beide Modelle wurden mit ili2c kompiliert; die Tabellen des Arbeitsspeichers hat ili2gpkg ' +
      'aus dem kompilierten Quellmodell abgeleitet und die Transferdatei 1:1 eingelesen.',
  },
  mapping: {
    needSetup: 'Wählen Sie zuerst im Schritt «Modelle und Daten» zwei Modelle und einen Datensatz.',
    errors: (n: number) => `${n} Fehler`,
    noErrors: 'keine Fehler',
    warnings: (n: number) => `${n} Warnungen`,
    mandatoryMissing: (n: number) => `${n} Pflichtattribute ohne Regel`,
    unread: (n: number, total: number) => `${n} von ${total} Quellattributen ungenutzt`,
    loadSolution: 'Lösung laden',
    loadExample: 'Beispiel-Abbildung laden',
    tabDiagram: 'Diagramm',
    tabText: 'UMLT-Text (HUTN)',
    tabXmi: 'XMI',
    tabService: 'Dienst (mdWFS)',
    tabFunctions: 'Funktionen',
    textOnly:
      'Diese Abbildung ist gültiges UMLT, lässt sich aber nicht als Diagramm zeigen: Eine Aktion ' +
      'verwendet denselben Pin unter zwei Namen. Bearbeiten Sie sie im Tab «UMLT-Text».',
    textHint:
      'Dieselbe Abbildung in der textuellen Notation von UMLT (Datei *.ilit). Der Text folgt dem ' +
      'Diagramm; umgekehrt übernehmen Sie Änderungen am Text mit der Schaltfläche darunter.',
    howTitle: 'So beschreiben Sie eine Transformation',
    how: [
      'Links stehen die Klassen des Quellmodells, rechts die des Zielmodells. Jede Zielklasse, die ' +
        'entstehen soll, braucht mindestens eine Regel — gestrichelte Klassen werden nicht erzeugt.',
      'Ziehen Sie ein Quellattribut auf ein Zielattribut. Daraus wird die Regel ' +
        'ziel->attribut := quelle->attribut; passen die Typen nicht, schlägt die Seite eine Funktion vor.',
      'Mit * markierte Zielattribute sind Pflicht (MANDATORY). Das Ergebnis ist erst modellkonform, ' +
        'wenn jedes davon eine Regel hat; rot markiert ist, was noch fehlt.',
      'Der Rahmen um eine Zielklasse ist eine TRAFO_ACTION. Das Feld «pro …» in seinem Kopf bestimmt, ' +
        'wie viele Zielobjekte entstehen: eines pro Objekt der dort gewählten Quellklasse.',
      'Mit dem Stift bearbeiten Sie eine Regel: feste Werte, Funktionen, Wertzuweisungslisten für ' +
        'Aufzählungen. Über das Filterfeld einer Quellklasse wählen Sie mit WHERE nur einen Teil der Objekte.',
    ],
    patternsTitle: 'Zwei Muster, die man nicht sofort sieht',
    patternArea:
      'Fläche aus Randlinien und Punkt: Liegen Randlinien und Bezeichnungspunkt in zwei Klassen, ' +
      'ziehen Sie zuerst ein Attribut der Klasse mit dem Punkt (sie bestimmt «pro …»), dann die ' +
      'Linien auf die Fläche. Daraus wird Topo.areabuilder(linien, punkt).',
    patternRole:
      'Beziehung: Ziehen Sie die Rolle der Quellklasse (→ name) auf die Rolle der Zielklasse. ' +
      'Das Zielobjekt verweist dann auf das Objekt, das aus dem verknüpften Quellobjekt entstanden ist.',
    viewsTitle: 'Was sehe ich hier?',
    views: [
      'Diagramm — die Abbildung zum Zeichnen. Linien sind Abbildungsregeln.',
      'UMLT-Text (HUTN) — dieselbe Abbildung als Text, wie in der Literatur (Datei *.ilit).',
      'XMI — dieselbe Abbildung als XML. So wird sie dem Dienst übergeben.',
      'Dienst (mdWFS) — die Aufrufe, mit denen die Transformation ausgeführt wird.',
    ],
    emptyCanvas:
      'Noch keine Regel. Beginnen Sie mit einer Zielklasse: Ziehen Sie ein Attribut von links auf ' +
      'ein Attribut dieser Klasse rechts. Gibt es zu diesen Modellen eine Beispiel-Abbildung, lässt ' +
      'sie sich oben rechts laden.',
    applyText: 'Text prüfen und übernehmen',
    textDirty: 'Der Text wurde geändert und ist noch nicht übernommen.',
    xmiHint:
      'Die dritte Darstellung derselben Abbildung. Nur sie lässt sich einem Dienst übergeben: ' +
      'Im DoTransform-Request stehen die Abbildungsregeln als XMI.',
    functionsHint:
      'Eine Abbildungsregel darf rechnen. Funktionen werden in UMLT deklariert und müssen im ' +
      'Transformationsdienst programmiert sein — diese hier sind es.',
    diagnostics: 'Was der Vergleich mit den beiden Modellen ergibt',
    error: 'Fehler',
    warning: 'Warnung',
    line: 'Zeile',
  },
  run: {
    hasErrors: 'Die Abbildung enthält Fehler und kann nicht ausgeführt werden.',
    refused: 'Der Dienst hat den DoTransform-Request abgelehnt — die Antwort steht im Tab «Dienst».',
    name: 'Name des Ergebnisses',
    button: 'Transformieren (DoTransform)',
    nothingYet: 'Noch keine Transformation ausgeführt.',
    sent: (status: number) =>
      `Der DoTransform-Request wurde gesendet (HTTP ${status}). Die Transformation läuft als Auftrag; ` +
      'danach steht ein gewöhnlicher WFS mit den transformierten Daten bereit.',
    log: 'Ablauf der Werkzeugkette',
    back: 'Zurück zur Abbildung',
  },
  canvas: {
    sourceModel: (name: string) => `Quellmodell ${name}`,
    targetModel: (name: string) => `Zielmodell ${name}`,
    notAPin: 'noch nicht verwendet',
    objects: (n: number) => `${n} Objekte`,
    unsupported: 'Als Zielklasse: in eine Klassenhierarchie (EXTENDS) schreiben wird nicht unterstützt.',
    wherePlaceholder: (pin: string) => `WHERE … z. B. ${pin}->attribut > 0`,
    whereLabel: (cls: string) => `Selektion der Objekte von ${cls}`,
    pickSource: (cls: string, name: string) => `${cls}.${name} als Quelle aufnehmen`,
    mandatoryMissing: 'Pflicht — keine Regel',
    noRule: '—',
    editRule: (name: string) => `Regel für ${name} bearbeiten`,
    removeRule: (name: string) => `Regel für ${name} entfernen`,
    notProduced: 'wird nicht erzeugt',
    classMenu: (cls: string) => `Optionen für ${cls}`,
    createTogether: 'Gemeinsam erzeugen mit …',
    mergeInto: (action: string) => `in ${action} aufnehmen`,
    ownAction: 'eigene TRAFO_ACTION',
    runsPer: 'Die Aktion läuft einmal pro Objekt dieser Klasse',
    perObject: 'pro',
    legendCopy: 'Wert wird unverändert übernommen',
    legendComputed: 'Wert wird berechnet (Funktion, Wertzuweisungsliste)',
    cancelPick: (name: string) => `Auswahl «${name}» aufheben (Esc)`,
    clear: 'Alle Regeln entfernen',
  },
  rule: {
    expression: 'Abbildungsregel',
    expressionHint:
      'Ein Quellattribut (inputPin->attribut), eine Konstante ("Text", 12.5, #aufzaehlwert) oder ' +
      'eine Funktion davon.',
    roleHint:
      'Eine Rolle verweist auf ein Objekt: das Zielobjekt, das aus dem angegebenen Quellobjekt ' +
      'entstanden ist (inputPin->rolle), oder ein Output-Pin derselben Aktion.',
    constant: 'Fester Wert:',
    sourceAttributes: 'Quellattribute einfügen',
    functions: 'Funktion einfügen',
    pickFunction: 'Funktion wählen',
    insert: 'Einfügen',
    origin: {
      literature: 'aus der Literatur',
      lecture: 'Schreibweise der Vorlesung',
      platform: 'Ergänzung der Plattform',
    } as Record<string, string>,
    createMap: (name: string) => `Wertzuweisungsliste ${name} anlegen`,
    mapHint: 'Links der Wert im Quellmodell, rechts der Wert im Zielmodell.',
    mapKey: 'Wert im Quellmodell',
    mapValue: 'Wert im Zielmodell',
    removeEntry: 'Eintrag entfernen',
    addEntry: 'Eintrag hinzufügen',
    remove: 'Regel entfernen',
    cancel: 'Abbrechen',
    save: 'Übernehmen',
  },
  report: {
    notValidated: 'Die Validierung konnte nicht ausgeführt werden.',
    valid: 'Die Daten sind modellkonform.',
    invalid: (n: number) => `Nicht modellkonform: ${n} Fehler.`,
    warnings: (n: number) => `${n} Warnungen`,
    objects: 'Objekte',
    targetVerdict: (model: string) => `Ergebnis gegen das Zielmodell ${model} geprüft`,
    sourceVerdict: (model: string) => `Quelldaten gegen das Quellmodell ${model} geprüft`,
    sourceObjects: 'Quellobjekte gelesen',
    notTransferred: 'davon nicht übertragen',
    targetObjects: 'Zielobjekte geschrieben',
    problems: 'Werte, die nicht passten',
    downloads: 'Ergebnis herunterladen',
    file: {
      'target.xtf': 'Zieldaten (XTF)',
      'target.itf': 'Zieldaten (ITF)',
      'target.gml': 'INTERLIS-GML',
      'target.gpkg': 'GeoPackage',
      'mapping.ilit': 'Abbildung (UMLT)',
      'mapping.xmi': 'Abbildung (XMI)',
      'validation.log': 'Validierungsprotokoll',
      'report.json': 'Bericht (JSON)',
    } as Record<string, string>,
    gmlNote:
      'XTF und INTERLIS-GML (eCH-0118) sind zwei Kodierungen desselben Ergebnisses; beide leitet ' +
      'ili2gpkg aus dem Zielmodell ab. Das GeoPackage ist der Arbeitsspeicher selbst und lässt ' +
      'sich direkt in QGIS öffnen.',
    tabWhat: 'Was geschah',
    tabLoss: 'Vollständig? Umkehrbar?',
    tabMap: 'Vorher / nachher',
    tabService: 'Dienst (mdWFS · WFS)',
    tabLineage: 'Herkunft',
    runs: 'Durchläufe',
    created: 'erzeugt',
    join: {
      role: 'über Rolle',
      virtual: 'über virtuelle Assoziation',
      set: 'als Ganzes',
    } as Record<string, string>,
    runsPer: (n: number, cls: string) => `${n} × ${cls}`,
    dropped: (n: number) => `${n} ohne Partner verworfen (Equijoin)`,
    links: 'Verknüpfungen',
    linkHow: 'entstanden durch',
    howRule: 'Abbildungsregel',
    howSameAction: 'gemeinsame Erzeugung in einer Aktion',
    howSource: (name: string) => `Assoziation ${name} des Quellmodells (automatisch übernommen)`,
    problemsTitle: 'Die Transformation lief — diese Werte passten nicht ins Zielmodell',
    lossIntro:
      'Eine semantische Transformation ist im Allgemeinen weder vollständig noch umkehrbar ' +
      '(Staub 2009). Hier steht, was das für diese Abbildung konkret heisst.',
    lostTitle: (n: number) => `Im Quellmodell vorhanden, nicht übertragen (${n})`,
    lostText:
      'Diese Attribute liest keine Regel. Was hier steht, lässt sich aus den Zieldaten nicht ' +
      'zurückgewinnen — die Transformation ist nicht umkehrbar.',
    objectsLost: (lost: number, total: number, name: string) =>
      `${lost} von ${total} Objekten der Klasse ${name} wurden nicht übertragen.`,
    missingTitle: (n: number) => `Im Zielmodell verlangt, nicht gefüllt (${n})`,
    missingText:
      'Für diese Attribute gibt es keine Regel. Pflichtattribute (*) darunter machen das Ergebnis ' +
      'ungültig — die Transformation ist nicht vollständig.',
    classNotProduced: (name: string) => `Klasse ${name} wird nicht erzeugt.`,
    lineageIntro: 'Aus welchen Quellobjekten jedes Zielobjekt entstanden ist.',
    targetObject: 'Zielobjekt',
    madeFrom: 'entstanden aus',
    lineageTruncated: 'Die Liste ist gekürzt.',
  },
  map: {
    empty: 'Keine Geometrien.',
    source: (name: string) => `Quelldaten (${name})`,
    target: (name: string) => `Zieldaten (${name})`,
    note: (srs: number) =>
      `Gezeichnet in den Koordinaten der Daten (EPSG:${srs}), ohne Hintergrundkarte. Beide Bilder ` +
      'stammen aus je einem gewöhnlichen WFS (GetFeature).',
  },
  service: {
    intro:
      'Dieselbe Transformation als Folge von Dienstaufrufen, wie sie das mdWFS-Projekt beschreibt. ' +
      'Jeder Aufruf wird wirklich gesendet; die Antwort erscheint so, wie sie ankommt.',
    capsNote:
      'Ein mdWFS listet nicht Objekttypen auf, sondern konzeptionelle Modelle: das Quellmodell ' +
      'seiner Daten und ein Zielmodell pro ausgeführter Transformation.',
    describeNote:
      'Mit OUTPUTFORMAT=XMI liefert der Dienst das konzeptionelle Modell selbst — die Grundlage, ' +
      'auf der ein Client die Abbildungsregeln definiert. (Erzeugt von ili2c.)',
    doTransformNote:
      'Der Request trägt das Quellmodell, einen Verweis auf das Zielmodell und die ' +
      'Abbildungsregeln als XMI. Die Antwort nennt die Adresse des neuen WFS.',
    noRequestYet: 'Der Request entsteht, sobald die Abbildung fehlerfrei ist.',
    wfsCapsNote:
      'Der WFS, den DoTransform erzeugt hat. Er nennt die Klassen des Zielmodells als Objekttypen ' +
      'und verrät nichts über die Herkunft der Daten.',
    wfsDescribeNote: 'Das XML-Schema eines Objekttyps, abgeleitet aus dem Zielmodell.',
    wfsFeatureNote: 'Die transformierten Objekte in GML — für jeden gewöhnlichen WFS-Client.',
    wfsLater: 'Die Aufrufe des Ergebnis-WFS erscheinen hier nach der ersten Transformation.',
    send: 'Senden',
    failed: 'Der Aufruf ist fehlgeschlagen.',
  },
  viewer: {
    open: 'Modelle zeigen',
    title: 'Quell- und Zielmodell',
    source: 'Quellmodell',
    target: 'Zielmodell',
    both: 'Nebeneinander',
    loading: 'Wird geladen …',
    failed: 'Das Modell konnte nicht geladen werden.',
    hint: 'Ein Klick auf einen Namen markiert ihn in beiden Modellen.',
  },
}

export type TransformMessages = typeof transformDe
