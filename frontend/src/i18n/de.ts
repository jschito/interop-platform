/**
 * German UI text — the source of truth for the shape of every translation.
 *
 * `Messages` is derived from this object, so a key missing in en.ts is a type
 * error rather than a blank label that a participant finds in class. Values are
 * plain strings, or functions where something has to be spliced in.
 *
 * Strings that need emphasis or code use the same two-token markup as the
 * instructor hints (**bold**, `code`) and are rendered with <HintText>.
 */
import { mddtwrDe } from './mddtwr.de'
import { transformDe } from './transform.de'

export const de = {
  meta: {
    title: 'Interoperabilität GIS — Kursplattform',
  },
  common: {
    appName: 'Interoperabilität GIS',
    language: 'Sprache',
    colorScheme: 'Hell/Dunkel umschalten',
    copy: 'Kopieren',
    copied: 'Kopiert',
    show: 'Anzeigen',
    hide: 'Verbergen',
    cancel: 'Abbrechen',
    chooseFile: 'Datei auswählen',
    uploading: 'Datei wird hochgeladen …',
    reupload: 'Erneut hochladen',
    targetSchema: 'Zielschema',
    chooseSchema: 'Schema wählen',
    claimSeatFirst: 'Zuerst Platz beanspruchen',
    backToApp: 'Zurück zur Anwendung',
  },
  nav: {
    overview: 'Übersicht',
    seat: 'Datenbank-Zugang',
    convert: 'Konversion (ogr2ogr)',
    interlis: 'INTERLIS (ili2pg)',
    validate: 'Validierung',
    diagram: 'Modell-Diagramm',
    data: 'Daten & Karte',
    csv: 'CSV-Ansicht',
    linkedData: 'Linked Data (SPARQL)',
    ogc: 'OGC-Webdienste',
    transform: 'Semantische Transformation',
    mddtwr: 'Vollständige MDDTWR',
    courses: 'Kursverwaltung',
    account: 'Konto',
    mcp: 'MCP-Zugang (GeoAI)',
    privacy: 'Datenschutz',
    imprint: 'Impressum',
    cookies: 'Cookies',
    logout: 'Abmelden',
    menu: 'Menü',
  },
  consent: {
    title: 'Datenschutz',
    text:
      'Diese Plattform setzt nur ein technisch notwendiges Sitzungs-Cookie für die Anmeldung. ' +
      'Es gibt kein Tracking, keine Analyse-Cookies und keine Inhalte von Drittanbietern. ' +
      'Auf Wunsch merkt sich Ihr Browser zusätzlich Sprache und Farbschema.',
    more: 'Mehr dazu in der',
    policyLink: 'Datenschutzerklärung',
    settings: 'Einstellungen',
    necessaryOnly: 'Nur notwendige',
    acceptAll: 'Alle akzeptieren',
    dialogTitle: 'Cookie-Einstellungen',
    save: 'Auswahl speichern',
  },
  auth: {
    tagline: 'Kursplattform für PostGIS, ogr2ogr und INTERLIS',
    login: 'Anmelden',
    register: 'Registrieren',
    email: 'E-Mail',
    password: 'Passwort',
    name: 'Name',
    minLength: (n: number) => `Mindestens ${n} Zeichen`,
    courseCode: 'Kurscode',
    courseCodeExample: 'z. B. iat26',
    enrollmentKey: 'Kursschlüssel',
    createAccount: 'Konto erstellen',
    registerHint:
      'Die Registrierung ist nur mit dem Kurscode und dem Kursschlüssel möglich, die Sie von der ' +
      'Kursleitung erhalten haben.',
    forgotPassword: 'Passwort vergessen? Wenden Sie sich an die Kursleitung.',
    sessionExpired: 'Ihre Sitzung ist abgelaufen. Bitte melden Sie sich erneut an.',
  },
  overview: {
    welcome: (name: string) => (name ? `Willkommen, ${name}` : 'Willkommen'),
    yourAccess: 'Ihr Datenbank-Zugang',
    accessSummary: (role: string, host: string) => `Benutzer ${role} auf ${host}`,
    showCredentials: 'Zugangsdaten anzeigen',
    noSeat: 'Beanspruchen Sie zuerst einen Platz, um einen Datenbank-Zugang zu erhalten.',
    claimSeat: 'Platz beanspruchen',
    localIntro:
      'Diese Kopie gehört Ihnen allein: keine Anmeldung, kein Kurs. Ihre Datenbank ist ' +
      'bereit, und alle Werkzeuge laufen auf diesem Computer.',
    steps: {
      federal: {
        title: 'Bundesdaten holen',
        text: 'Das Kulturgüterschutzinventar (KGS) und das ISOS einmal laden.',
      },
      seat: {
        title: 'Zugang holen',
        text: 'Platz beanspruchen und die Verbindungsdaten für QGIS erhalten.',
      },
      interlis: {
        title: 'INTERLIS importieren',
        text: 'Modell als Schema importieren, dann Katalog- und Inventardaten laden.',
      },
      validate: {
        title: 'Daten validieren',
        text: 'Eine Transferdatei gegen ihr Modell prüfen und die Befunde verstehen.',
      },
      convert: {
        title: 'Formate konvertieren',
        text: 'Mit ogr2ogr zwischen GeoPackage, Shapefile, GeoJSON, GML, DXF … wechseln.',
      },
      data: {
        title: 'Daten ansehen',
        text: 'Eigene Tabellen auf der Karte, als Attributtabelle oder per SQL prüfen.',
      },
      csv: {
        title: 'CSV untersuchen',
        text: 'Eine CSV-Datei filtern und darstellen — direkt im Browser, ohne Upload.',
      },
    },
    recentJobs: 'Letzte Aufträge',
    exportData: 'Meine Daten exportieren',
    exportFileName: 'meine-daten.json',
    noJobs: 'Noch keine Aufträge.',
  },
  jobs: {
    status: {
      queued: 'in der Warteschlange',
      running: 'läuft',
      succeeded: 'erfolgreich',
      failed: 'fehlgeschlagen',
      cancelled: 'abgebrochen',
    } as Record<string, string>,
    kind: {
      ogr2ogr: 'Konversion (ogr2ogr)',
      ili2pg_schemaimport: 'Schema-Import (ili2pg)',
      ili2pg_import: 'Datenimport (ili2pg)',
      ili2pg_export: 'Export (ili2pg)',
      ilivalidator: 'Validierung (ilivalidator)',
      ili2py_diagram: 'Modell-Diagramm (ili2c, ili2py)',
      umlt_setup: 'Modelle kompilieren, Daten laden (ili2c, ili2gpkg)',
      umlt_transform: 'Semantische Transformation (UMLT)',
      ogr_to_interlis: 'Originaldaten → INTERLIS (ogr2ogr, ili2gpkg)',
      interlis_to_ogr: 'INTERLIS → Zielformat (ogr2ogr)',
      federal_data: 'Bundesdaten (Download, ilivalidator)',
    } as Record<string, string>,
    download: 'Ergebnis herunterladen',
    failed: 'Fehlgeschlagen',
  },
  seat: {
    title: 'Datenbank-Zugang',
    noSeat:
      'Sie haben noch keinen Platz. Geben Sie Kurscode und Kursschlüssel ein, um einen ' +
      'Datenbank-Zugang zu erhalten.',
    localHint:
      'Ihre eigene Datenbank auf diesem Computer, mit je einem Schema für KGS, ISOS und ' +
      'Ergebnisse. Das sind die Verbindungsangaben für QGIS, pgAdmin oder psql.',
    staffHint:
      'Sie betreiben diese Plattform: Plätze gehören zu einem Kurs, und Kurscode und ' +
      'Kursschlüssel legen Sie beim Erstellen selbst fest. Danach geben Sie beide hier ein.',
    staffLink: 'Kurs erstellen',
    claim: 'Platz beanspruchen',
    copyUri: 'Verbindungs-URI kopieren',
    host: 'Host',
    port: 'Port',
    database: 'Datenbank',
    user: 'Benutzer',
    password: 'Passwort',
    sslMode: 'SSL-Modus',
    schemas: 'Ihre Schemas',
    qgis:
      'Layer → Datenquellenverwaltung → PostgreSQL → Neu. Host, Port, Datenbank und Benutzer wie ' +
      'oben eintragen, SSL-Modus auf `require` stellen. Ihr `search_path` ist bereits auf Ihre ' +
      'eigenen Schemas gesetzt.',
    accessOpen: (until: string) =>
      'Die Datenbank ist von ausserhalb erreichbar — für QGIS, pgAdmin und die Kommandozeile — ' +
      `bis und mit **${until}**.`,
    accessOpensOn: (from: string) =>
      'Von ausserhalb ist die Datenbank zurzeit **nicht erreichbar**; sie öffnet am ' +
      `**${from}** mit dem Kursbeginn. Die Seiten dieser Plattform funktionieren trotzdem.`,
    accessClosed:
      'Von ausserhalb ist die Datenbank zurzeit **nicht erreichbar**, weil kein Kurs läuft. Die ' +
      'Seiten dieser Plattform funktionieren trotzdem.',
  },
  convert: {
    title: 'Konversion mit ogr2ogr',
    intro:
      'Laden Sie eine Vektordatei hoch (Shapefile als ZIP, GeoPackage, GeoJSON, GML, DXF, KML …) ' +
      'und konvertieren Sie sie in ein anderes Format — oder direkt in Ihr eigenes PostGIS-Schema.',
    file: 'Datei',
    previousUpload: 'Oder eine bereits hochgeladene Datei verwenden',
    targetFormat: 'Zielformat',
    fileName: 'Dateiname',
    defaultFileName: 'konvertiert',
    targetCrs: 'Ziel-CRS (optional)',
    run: 'Konvertieren',
    needFile:
      'Wählen Sie zuerst eine Datei aus. Sie wird automatisch hochgeladen, danach lässt sie sich ' +
      'konvertieren.',
    needSchema:
      'Für das Ziel PostGIS brauchen Sie einen Kursplatz mit eigenem Schema. Ohne Platz können ' +
      'Sie in ein Dateiformat konvertieren.',
    // The API labels its formats in English; these are the ones that need words.
    formatLabels: {
      'ESRI Shapefile': 'Shapefile (gezippt)',
      PostgreSQL: 'PostGIS (eigenes Schema)',
    } as Record<string, string>,
  },
  interlis: {
    title: 'INTERLIS-Import mit ili2pg',
    intro:
      'Erst das Modell als Schema importieren, danach Katalog- und Inventardaten laden. Die ' +
      'Optionen entsprechen exakt denen aus dem bisherigen Kursskript.',
    schemaDescription: 'Eines Ihrer eigenen Schemas',
    step1: '1. Schema',
    step1Description: 'Modell importieren',
    model: 'INTERLIS-Modell',
    modelExample: 'z. B. KGS_PBC_V2_2 oder ISOS_V2',
    startSchemaImport: 'Schema-Import starten',
    step2: '2. Daten',
    step2Description: 'Katalog / Inventar',
    transferFile: 'Transferdatei',
    dataset: 'Dataset-Name',
    datasetExample: 'z. B. KGS_Katalog, KGS_Inventar, ISOS_Katalog, ISOS_Inventar',
    importData: 'Daten importieren',
  },
  validate: {
    title: 'INTERLIS-Validierung',
    intro:
      'Prüft eine Transferdatei gegen ihr INTERLIS-Modell — genau der Schritt, den ein ' +
      'Datenempfänger vor der Übernahme ausführt. Es braucht dafür weder ein eigenes Java noch ' +
      'einen Datenbankplatz: geprüft wird die Datei, nicht die Datenbank.',
    file: 'Transferdatei (.xtf, .itf, .xml)',
    previousUpload: 'Oder eine bereits hochgeladene Datei',
    material: 'Oder ein Kursdatensatz',
    materialDescription:
      'Die Transferdateien der Übungen, darunter KGS und ISOS — nützlich als Referenz für eine gültige Datei',
    forceModel: 'Modell erzwingen (optional)',
    forceModelDescription:
      'Normalerweise leer lassen: ilivalidator liest das Modell aus dem Dateikopf. Nur ausfüllen, ' +
      'wenn genau dieser Kopf falsch ist.',
    forceModelExample: 'z. B. KGS_PBC_V2_2',
    run: 'Validieren',
    needSource:
      'Wählen Sie eine eigene Datei (wird automatisch hochgeladen) oder einen Kursdatensatz. Zum ' +
      'Ausprobieren eignet sich **exercise_data/KGS_with_errors.xtf** — eine absichtlich ' +
      'fehlerhafte Datei.',
    history: 'Bisherige Validierungen',
    colFile: 'Datei',
    colResult: 'Ergebnis',
    colErrors: 'Fehler',
    colWarnings: 'Warnungen',
    colTime: 'Zeitpunkt',
    colSeat: 'Platz',
    colPerson: 'Person',
    overviewTitle: 'Übersicht Teilnehmende',
    overviewHint: 'Jeweils die letzte Validierung pro Person. Aktualisiert sich alle 30 Sekunden.',
    overviewEmpty: 'Noch keine Validierungen.',
    notRun: 'nicht ausgeführt',
    valid: 'gültig',
    invalid: 'ungültig',
    running: 'Validierung läuft …',
    queued: 'In der Warteschlange …',
    toolRunning: 'ilivalidator läuft …',
    failedTitle: 'Die Prüfung konnte nicht durchgeführt werden',
    failedText:
      'Das ist kein Befund über Ihre Daten — das Werkzeug selbst ist nicht durchgelaufen. Das ' +
      'Rohprotokoll unten zeigt, woran es lag.',
    showRaw: 'Rohprotokoll anzeigen',
    hideRaw: 'Rohprotokoll ausblenden',
    conform: 'Datei ist modellkonform',
    notConform: 'Datei ist nicht modellkonform',
    model: 'Modell',
    errors: 'Fehler',
    warnings: 'Warnungen',
    infos: 'Hinweise',
    noFindings: 'Keine Befunde. Die Datei kann so an einen Empfänger übergeben werden.',
    severity: {
      error: 'Fehler',
      warning: 'Warnung',
      info: 'Hinweis',
    } as Record<string, string>,
    explanation: 'Erläuterung',
    // The hints are instructor-written data in German; only the English UI says so.
    hintLanguageNote: '',
    colLine: 'Zeile',
    colClass: 'Klasse',
    colObject: 'Objekt (TID)',
    colMessage: 'Meldung',
    moreOccurrences: (n: number) =>
      `${n} weitere Vorkommen desselben Problems werden nicht einzeln aufgeführt.`,
  },
  data: {
    title: 'Daten & Karte',
    intro:
      'Alle Tabellen in Ihren eigenen Schemas. Die Abfragen laufen mit Ihrer eigenen ' +
      'Datenbankrolle — Sie sehen hier genau das, was Sie auch in QGIS sehen.',
    layers: 'Layer',
    noTables: 'Noch keine Tabellen. Importieren Sie zuerst Daten.',
    pickLayer: 'Wählen Sie einen Layer aus der Liste.',
    tabMap: 'Karte',
    tabRows: 'Attribute',
    tabSql: 'SQL',
    loadingGeometries: 'Lade Geometrien …',
    featureCount: (n: string) => `${n} Objekte (max. 5000), reprojiziert nach WGS 84.`,
    noBasemap: 'Hintergrundkarte © OpenStreetMap-Mitwirkende.',
    sqlLabel: 'SQL (nur lesend)',
    sqlDescription: 'Läuft mit Ihrer eigenen Rolle in einer Read-only-Transaktion.',
    run: 'Ausführen',
    rowCount: (n: string, truncated: boolean) => `${n} Zeilen${truncated ? ' (gekürzt)' : ''}`,
    noRows: 'Keine Zeilen.',
  },
  csv: {
    title: 'CSV-Ansicht',
    intro:
      'Tabelle filtern, sortieren und zwei Spalten gegeneinander darstellen. CSV ist der kleinste ' +
      'gemeinsame Nenner des Datenaustauschs: jedes System schreibt es, keines beschreibt es. Die ' +
      'Spaltentypen unten sind **geraten** — genau die Arbeit, die ein empfangendes System leisten ' +
      'muss, wenn kein Modell mitgeliefert wird.',
    file: 'CSV-Datei',
    fileDescription: 'Die Datei bleibt im Browser — sie wird nicht auf den Server geladen.',
    rows: (n: string) => `${n} Zeilen`,
    columns: (n: number) => `${n} Spalten`,
    numeric: (n: number) => `${n} numerisch`,
    afterFilter: (n: string) => `${n} nach Filter`,
    parseProblem: 'Die Datei liess sich nicht sauber lesen',
    parseLine: (row: number, message: string) => `Zeile ${row}: ${message}`,
    chart: 'Diagramm',
    chartHint: 'Zeigt die gefilterten Zeilen — die Filter in der Tabelle wirken direkt hier.',
    xAxis: 'X-Achse',
    yAxis: 'Y-Achse',
    yNotNeeded: 'bei Anzahl nicht nötig',
    aggregation: 'Zusammenfassung',
    aggNone: 'Jede Zeile einzeln',
    aggSum: 'Summe je Kategorie',
    aggMean: 'Mittelwert je Kategorie',
    aggCount: 'Anzahl je Kategorie',
    bar: 'Balken',
    line: 'Linie',
    truncated: (shown: number, total: string) =>
      `Es werden ${shown} von ${total} Werten dargestellt. Mehr Marken wären nicht mehr lesbar — ` +
      'grenzen Sie die Auswahl mit den Spaltenfiltern ein oder fassen Sie nach Kategorie zusammen.',
    skipped: (n: string) => `${n} Zeilen ohne verwertbaren Zahlenwert wurden übersprungen.`,
    countLabel: 'Anzahl',
    sumSuffix: ' (Summe)',
    meanSuffix: ' (Mittel)',
    table: 'Tabelle',
    resetFilters: 'Filter zurücksetzen',
    downloadFiltered: 'Gefiltert herunterladen',
    downloadPrefix: 'gefiltert_',
    defaultFileName: 'daten.csv',
    filterPlaceholder: 'filtern …',
    noMatch: 'Kein Treffer für diese Filter.',
    range: (from: number, to: number, total: string) => `Zeile ${from}–${to} von ${total}`,
  },
  chart: {
    empty: 'Keine darstellbaren Werte — wählen Sie eine Spalte mit Zahlen für die Y-Achse.',
    aria: (type: 'line' | 'bar', y: string, x: string) =>
      `${type === 'line' ? 'Liniendiagramm' : 'Balkendiagramm'}: ${y} nach ${x}`,
    emptyLabel: '(leer)',
  },
  linked: {
    title: 'Linked Open Data (SPARQL)',
    intro:
      'RDF macht Interoperabilität auf der semantischen Ebene erfahrbar: Sie fragen ' +
      '**Begriffe** ab (etwa „Gemeinde der Schweiz“, „Einwohnerzahl“), nicht die Tabellen eines ' +
      'bestimmten Datenbankschemas. Sie fragen den echten Wissensgraphen Wikidata ab, Ihr eigenes ' +
      'RDF und den **Wissensgraphen der Plattform**: die Bundesinventare KGS und ISOS aus der ' +
      'Kursdatenbank, einmal virtuell über PostGIS, einmal als Triplestore.',
    tabWikidata: 'Wikidata',
    tabOwn: 'Eigene Daten (RDF/Turtle)',
    tabGraph: 'Wissensgraph (PostGIS)',
    tabStore: 'Triplestore',
    graphIntro:
      'Ein **virtueller Wissensgraph**: Ontop übersetzt jede SPARQL-Abfrage in SQL auf die ' +
      'Kursdatenbank (PostGIS). Die Daten bleiben in den Tabellen, die ili2pg aus den Bundesmodellen ' +
      'KGS_PBC_V2_2 und ISOS_V2 erzeugt hat; eine kleine Ontologie und ein Mapping sagen, was die ' +
      'Spalten bedeuten. GeoSPARQL-Filter wie geof:sfWithin werden zu PostGIS-Funktionen mit ' +
      'räumlichem Index.',
    storeIntro:
      'Derselbe Graph, **materialisiert**: Ontop hat alle Tripel einmal ausgeschrieben, Apache Jena ' +
      'Fuseki hält sie im Speicher und rechnet GeoSPARQL selbst. Gleiche Abfrage, gleiche Antwort — ' +
      'vergleichen Sie die Antwortzeiten, besonders beim räumlichen Join (Beispiel 4).',
    graphPrefixes:
      'Vordefinierte Präfixe: kg:, res:, voc:, geo:, geof:, uom:, skos:, rdf:, rdfs:, owl:, xsd:, ch: ' +
      '— eigene PREFIX-Zeilen gehen vor. Nur SELECT und ASK.',
    graphExample: 'Beispielabfrage laden',
    answeredIn: (ms: number) => `Antwort in ${ms} ms`,
    example: 'Beispielabfrage laden (Übung O.3)',
    openWikidata: 'Wikidata Query Service öffnen ↗',
    sparql: 'SPARQL',
    wikidataHint:
      'Wikidata kennt alle Präfixe (wd:, wdt:, wikibase:, bd:, geo:) bereits — kein PREFIX nötig.',
    run: 'Abfrage ausführen',
    serverNote:
      'Läuft über den Server, nicht aus Ihrem Browser — Ihre IP-Adresse erreicht Wikidata nicht.',
    ownIntro:
      'Fügen Sie RDF im Turtle-Format ein (z. B. Ihre Übersetzung des INTERLIS-Modells aus ' +
      'Übung O.2) und fragen Sie es mit SPARQL ab. Alles läuft auf dem Server, ohne externen ' +
      'Dienst — föderierte SERVICE-Abfragen sind hier nicht möglich.',
    turtle: 'RDF (Turtle)',
    rows: (n: number) => `${n} Zeilen`,
    truncated: 'gekürzt',
    withCoord: (n: number) => `${n} mit Koordinate`,
    result: (b: boolean) => `Ergebnis: ${b ? 'true' : 'false'}`,
    noHits: 'Keine Treffer.',
    noBasemap: 'Hintergrundkarte © OpenStreetMap-Mitwirkende.',
  },
  ogc: {
    title: 'OGC-Webdienste',
    intro:
      'Interoperabilität über **Schnittstellen** statt über Dateien: Nicht der Datensatz wandert ' +
      'zum Empfänger, sondern der Empfänger fragt den Dienst — und zwar jeden Dienst mit derselben ' +
      'Grammatik. Auf dieser Seite sprechen Sie mit echten Diensten von swisstopo, von Kantonen und ' +
      'vom deutschen BKG: Sie lesen deren Selbstbeschreibung, legen Ebenen über eine ' +
      'OpenStreetMap-Karte und sehen zu jeder Ansicht die Anfrage, die Ihr Browser dafür stellt.',
    family: {
      wms: {
        title: 'WMS — Web Map Service',
        text:
          'Der **Server zeichnet** die Karte und schickt ein Bild (`GetMap`). Frei wählbar in ' +
          'Ausschnitt, Koordinatensystem und Stil; jede Anfrage wird neu gerendert. Einzelne ' +
          'Objekte lassen sich mit `GetFeatureInfo` abfragen.',
      },
      wmts: {
        title: 'WMTS — Web Map Tile Service',
        text:
          'Der Server liefert **vorgerenderte Kacheln** aus einem festen Gitter (`GetTile`). ' +
          'Schnell und zwischenspeicherbar — dafür nur die Zoomstufen, Gitter und Stile, die ' +
          'bereits existieren.',
      },
      wfs: {
        title: 'WFS — Web Feature Service',
        text:
          'Der Server liefert die **Objekte selbst** mit ihren Attributen (`GetFeature`) und auf ' +
          'Wunsch ihr Schema (`DescribeFeatureType`). Damit rechnen Sie weiter: Sie erhalten ' +
          'Geometrie, nicht Pixel.',
      },
      wcs: {
        title: 'WCS — Web Coverage Service',
        text:
          'Der Server liefert die **Messwerte** eines Rasters (`GetCoverage`) — Höhen in Metern ' +
          'statt eines fertig eingefärbten Bildes. Die Darstellung ist dann Ihre Entscheidung.',
      },
    },
    grammar:
      'Gemeinsame Grammatik: `?SERVICE=…&VERSION=…&REQUEST=…`, dazu die Parameter der jeweiligen ' +
      'Operation. Jeder Dienst beschreibt sich selbst über `REQUEST=GetCapabilities` — deshalb ' +
      'beginnt jede Erkundung dort.',
    tabExplore: 'Dienste erkunden',
    tabBuilder: 'WMS-Anfrage selbst bauen',
    services: {
      chWms: {
        label: 'swisstopo WMS · geo.admin.ch',
        text: 'Die Geodaten des Bundes als Kartenbilder — über tausend Ebenen, u. a. das KGS-Inventar.',
      },
      chWmts: {
        label: 'swisstopo WMTS · geo.admin.ch',
        text: 'Dieselben Karten als vorgerenderte Kacheln, inklusive Zeitreihen (Dimension „Time“).',
      },
      avWms: {
        label: 'Amtliche Vermessung WMS · geodienste.ch',
        text: 'Die schweizweit zusammengeführte amtliche Vermessung als Kartenbild.',
      },
      zhWfs: {
        label: 'Kanton Zürich WFS (OGD) · maps.zh.ch',
        text: 'Über 500 Objektarten als Vektordaten, mit GeoJSON-Ausgabe und Attributen.',
      },
      avWfs: {
        label: 'Amtliche Vermessung WFS · geodienste.ch',
        text: 'Dieselben AV-Daten als Objekte: Bodenbedeckung, Liegenschaften, Gebäudeadressen.',
      },
      bkgWcs: {
        label: 'Höhenmodell WCS · BKG (Deutschland)',
        text: 'Das Geländemodell DGM200 als Coverage: Höhenwerte in Metern statt eines Bildes.',
      },
      osmWms: {
        label: 'OpenStreetMap als WMS · terrestris',
        text: 'Dieselben OSM-Daten, die hier als Hintergrundkacheln liegen — als klassischer WMS.',
      },
    },
    step1: '1 · Dienst wählen',
    service: 'Dienst',
    serviceOwn: 'Eigene URL …',
    ownUrl: 'URL eines OGC-Dienstes',
    ownKind: 'Diensttyp',
    allowedHosts: (hosts: string) => `Freigegebene Server: ${hosts}`,
    request: 'Diese Anfrage geht an den Dienst',
    send: 'GetCapabilities senden',
    openRaw: 'Original öffnen ↗',
    proxyNote:
      'XML- und GeoJSON-Antworten holt der Server für Sie (die Dienste erlauben keinen direkten ' +
      'Browser-Zugriff); Kartenbilder und Kacheln lädt Ihr Browser selbst.',
    step2: '2 · Antwort lesen',
    meta: {
      version: 'Version',
      provider: 'Anbieter',
      layers: 'Ebenen',
      formats: 'Bildformate',
      infoFormats: 'GetFeatureInfo-Formate',
      crs: 'Koordinatensysteme',
      outputFormats: 'Ausgabeformate',
      coverages: 'Coverages',
      fees: 'Nutzungsbedingungen',
    },
    fetched: (size: string, ms: number) => `${size} in ${ms} ms`,
    cached: 'aus dem Zwischenspeicher',
    showXml: 'Rohes XML anzeigen',
    hideXml: 'Rohes XML ausblenden',
    xmlTruncated: (lines: number) => `Gekürzt auf die ersten ${lines} Zeilen.`,
    search: 'In den Ebenen suchen',
    shown: (shown: number, total: number) => `${shown} von ${total} angezeigt`,
    step3: '3 · Ebene verwenden',
    pickLayer: 'Wählen Sie eine Ebene aus der Liste.',
    identifier: 'Name (maschinenlesbar)',
    opacity: 'Deckkraft',
    style: 'Stil',
    format: 'Format',
    zoomToLayer: 'Auf die Ausdehnung zoomen',
    legend: 'Legende',
    queryableHint: 'Klicken Sie in die Karte, um an dieser Stelle `GetFeatureInfo` zu stellen.',
    notQueryable: 'Diese Ebene beantwortet kein GetFeatureInfo (`queryable=0`).',
    currentRequest: 'Die Anfrage zur aktuellen Kartenansicht',
    tileTemplate: 'Kachel-Vorlage, die die Karte einsetzt',
    tileMath: (z: number, x: number, y: number) =>
      `Kartenmitte bei Zoomstufe ${z} liegt in Kachel x=${x}, y=${y}.`,
    openTile: 'Diese eine Kachel öffnen ↗',
    infoResult: 'Antwort auf GetFeatureInfo',
    infoEmpty: 'An dieser Stelle liefert der Dienst kein Objekt.',
    infoPending: 'GetFeatureInfo läuft …',
    wmtsNoGrid:
      'Diese Ebene wird nicht im Gitter EPSG:3857 angeboten. Ein WMTS ist an seine Kachelgitter ' +
      'gebunden — genau das ist der Preis für die Geschwindigkeit. Wählen Sie eine andere Ebene ' +
      'oder denselben Datensatz über den WMS.',
    dimensionLabel: (name: string) => `Dimension „${name}“`,
    describe: 'DescribeFeatureType',
    attributes: 'Attribute laut Schema',
    colAttribute: 'Attribut',
    colType: 'Typ',
    colOptional: 'optional',
    loadFeatures: 'GetFeature für den Kartenausschnitt',
    maxFeatures: 'Höchstens',
    swapAxes: 'BBOX in der Reihenfolge Länge/Breite schreiben',
    swapAxesHint:
      'Die BBOX trägt ihr Koordinatensystem als `urn:ogc:def:crs:EPSG::4326` — und das bedeutet ' +
      '**Breite zuerst**. Schreiben Sie dieselben Zahlen in der gewohnten Reihenfolge, antwortet ' +
      'ein normkonformer Dienst mit null Objekten.',
    featureCount: (n: number) => `${n} Objekte geladen`,
    featuresEmpty:
      'Null Objekte. Entweder liegt hier nichts, oder die Achsenfolge der BBOX stimmt nicht.',
    noJsonOutput:
      'Dieser Dienst bietet kein GeoJSON an. Die Objekte kommen als GML — Sie können die Antwort ' +
      'unten roh ansehen, aber nicht auf der Karte darstellen.',
    swapDetected:
      'Der Dienst hat Breite und Länge vertauscht geliefert; für die Karte wurde die Reihenfolge ' +
      'korrigiert.',
    attributeTable: 'Attribute der geladenen Objekte',
    downloadGeojson: 'GeoJSON herunterladen',
    geojsonFileName: 'wfs-objekte.geojson',
    describeCoverage: 'DescribeCoverage',
    coverageCrs: 'Koordinatensystem',
    coverageGrid: 'Gitter',
    coverageResolution: 'Zellgrösse',
    coverageExtent: 'Ausdehnung',
    subset: 'Ausschnitt (in den Einheiten des Dienstes)',
    getCoverage: 'GetCoverage — Werte holen',
    coverageValues: (rows: number, cols: number) => `${rows} × ${cols} Werte`,
    coverageStats: (min: string, max: string, mean: string) =>
      `tiefster Wert ${min}, höchster ${max}, Mittel ${mean}`,
    coverageHint:
      'Das ist der Unterschied zum WMS: Sie erhalten **Zahlen**, kein Bild. Die Farbskala unten ' +
      'ist eine Entscheidung dieser Seite, nicht des Dienstes — beim WMS trifft sie der Server.',
    coverageValueAt: (value: string) => `Wert: ${value}`,
    downloadTiff: 'Denselben Ausschnitt als GeoTIFF ↗',
    builder: {
      intro:
        'Hier bauen Sie eine `GetMap`-Anfrage von Hand. Ändern Sie einen Parameter und sehen Sie, ' +
        'was der Dienst daraus macht — auch dann, wenn er etwas anderes versteht, als Sie meinten.',
      preset: 'Beispiel laden',
      presets: {
        lv95: 'Korrekt: LV95 (EPSG:2056), WMS 1.3.0',
        latLon: 'EPSG:4326 in 1.3.0 — Breite zuerst (korrekt)',
        lonLat: 'EPSG:4326 in 1.3.0 — Länge zuerst (falsch)',
        oneOneOne: 'WMS 1.1.1 mit SRS=EPSG:4326 (Länge zuerst, korrekt)',
        distorted: 'WIDTH/HEIGHT passen nicht zur BBOX',
        unknownLayer: 'Unbekannte Ebene → ServiceException',
        composite: 'Zwei Ebenen in einer Anfrage',
      },
      url: 'GetMap-URL',
      apply: 'Anfrage senden',
      parameters: 'Parameter',
      colParameter: 'Parameter',
      colValue: 'Wert',
      preview: 'Antwort des Dienstes',
      interpreted: (west: string, south: string, east: string, north: string) =>
        `Der Dienst liest diesen Kasten als Länge ${west}–${east}, Breite ${south}–${north}.`,
      latFirstNote:
        'In WMS **1.3.0** gilt für `EPSG:4326` die Achsenfolge der EPSG-Definition: Breite zuerst. ' +
        'In 1.1.1 (`SRS=`) gilt Länge zuerst. Dieselben vier Zahlen bezeichnen also je nach ' +
        'Version zwei verschiedene Kästen.',
      unknownCrs:
        'Dieses Koordinatensystem kann die Seite nicht in die Karte rechnen. Das Bild rechts ist ' +
        'trotzdem die echte Antwort des Dienstes.',
      aspectWarning: (factor: string) =>
        `Das Seitenverhältnis von BBOX und Bildgrösse weicht um den Faktor ${factor} ab — der ` +
        'Dienst liefert ein verzerrtes Bild. Ein WMS prüft das nicht, er zeichnet, was Sie verlangen.',
      loadFailed:
        'Der Browser konnte die Antwort nicht als Bild darstellen. Das ist der übliche Fall bei ' +
        'einem Fehler: Der Dienst antwortet mit XML, nicht mit einem Bild.',
      diagnose: 'Antwort als Text ansehen',
      diagnosing: 'Wird geholt …',
      response: 'Antwort',
      binaryResponse: (type: string, size: string) => `${type}, ${size} — also tatsächlich ein Bild.`,
      openImage: 'Bild in neuem Tab öffnen ↗',
    },
    errors: {
      notAllowed:
        'Diese URL wird nicht abgerufen. Erlaubt sind nur die aufgeführten Server, jeweils über ' +
        'https, ohne Port und ohne Zugangsdaten.',
      tooLarge:
        'Die Antwort ist zu gross. Grenzen Sie die Anfrage ein — kleinerer Ausschnitt, kleineres ' +
        'COUNT.',
      unreachable: 'Der Dienst ist gerade nicht erreichbar. Versuchen Sie es in einem Moment erneut.',
      rateLimited: 'Zu viele Anfragen in kurzer Zeit. Bitte warten Sie einen Moment.',
      notADocument: (type: string) =>
        `Die Antwort ist kein lesbares Dokument, sondern ${type}. Prüfen Sie REQUEST und FORMAT.`,
      notFeatures:
        'Die Antwort ist zwar JSON, aber keine Objektsammlung (kein `features`-Array). ' +
        'Prüfen Sie TYPENAMES und OUTPUTFORMAT.',
      badXml: 'Die Antwort liess sich nicht als XML lesen.',
      serviceException: 'Der Dienst hat eine Fehlermeldung zurückgegeben',
    },
  },
  admin: {
    title: 'Kursverwaltung',
    newCourse: 'Neuer Kurs',
    closed: 'geschlossen',
    summary: (claimed: number, total: number, schemas: string) =>
      `${claimed}/${total} Plätze vergeben · Schemas: ${schemas}`,
    credentialsCsv: 'Zugangsdaten (CSV)',
    seats: 'Plätze',
    delete: 'Löschen',
    confirmDelete: (code: string) =>
      `Kurs ${code} mit allen Schemas, Rollen und Daten unwiderruflich löschen?`,
    colNo: 'Nr.',
    colRole: 'Rolle',
    colClaimedBy: 'Vergeben an',
    free: 'frei',
    resetPassword: 'Passwort neu',
    confirmReset: (role: string) =>
      `Neues Datenbank-Passwort für ${role} setzen? Die bisherigen Zugangsdaten funktionieren ` +
      'danach sofort nicht mehr.',
    createTitle: 'Neuen Kurs anlegen',
    createIntro:
      'Legt Gruppenrolle, Login-Rollen und Schemas in der Kursdatenbank an. Die Rollen laufen ' +
      'automatisch ab (Kursende + Karenzfrist).',
    code: 'Kurscode',
    codeDescription: 'Kleinbuchstaben, wird auch als Rollenname verwendet',
    courseTitle: 'Titel',
    seatCount: 'Plätze',
    seatPad: 'Stellen der Nummer',
    seatPadDescription: '2 → iat26_01',
    suffixes: 'Schema-Suffixe',
    suffixesDescription:
      'Pro Platz wird je ein Schema angelegt. Gleichzeitig laufende Kurse brauchen verschiedene Suffixe.',
    startsOn: 'Beginn',
    endsOn: 'Ende',
    graceDays: 'Karenztage',
    graceDaysDescription: 'Tage nach Kursende, an denen die Zugänge noch gültig sind',
    enrollmentKey: 'Kursschlüssel',
    enrollmentKeyDescription:
      'Teilnehmende brauchen ihn zur Registrierung. Leer lassen = keine Selbstregistrierung.',
    create: 'Kurs anlegen',
    edit: 'Bearbeiten',
    editTitle: (code: string) => `Kurs ${code} bearbeiten`,
    editIntro:
      'Beginn, Ende und Karenzfrist bestimmen, wann die Zugangsdaten der Plätze gültig sind und ' +
      'wann die Datenbank von ausserhalb erreichbar ist: vom ersten Kurstag bis und mit dem ' +
      'letzten Tag der Karenzfrist. Eine Änderung gilt sofort für alle Plätze.',
    accessWindow: (from: string, until: string) =>
      `Datenbank von ausserhalb erreichbar: ${from} bis und mit ${until}`,
    isOpen: 'Registrierung offen',
    isOpenDescription:
      'Ausgeschaltet können keine neuen Plätze mehr beansprucht werden; bestehende Zugänge bleiben.',
    newEnrollmentKey: 'Neuer Kursschlüssel',
    newEnrollmentKeyDescription: 'Leer lassen, um den bisherigen zu behalten.',
    removeEnrollmentKey: 'Kursschlüssel entfernen — keine Selbstregistrierung mehr',
    save: 'Speichern',
  },
  account: {
    title: 'Konto',
    signedInAs: (email: string) => `Angemeldet als ${email}`,
    changePassword: 'Passwort ändern',
    currentPassword: 'Aktuelles Passwort',
    newPassword: 'Neues Passwort',
    repeatPassword: 'Neues Passwort wiederholen',
    mismatch: 'Die Passwörter stimmen nicht überein',
    changed: 'Passwort geändert. Ihre bestehende Sitzung bleibt gültig.',
    myData: 'Meine Daten',
    myDataText:
      'Sie können jederzeit alle über Sie gespeicherten Daten herunterladen oder Ihr Konto ' +
      'löschen (Art. 15 bzw. Art. 17 DSGVO, Art. 25 bzw. Art. 32 revDSG).',
    export: 'Daten exportieren (JSON)',
    changeConsent: 'Cookie-Einwilligung ändern',
    deleteTitle: 'Konto löschen',
    deleteIntro: 'Beim Löschen des Kontos geschieht Folgendes:',
    deleteItems: [
      'Konto, Uploads und Auftragsprotokolle werden entfernt.',
      'Ihr Kursplatz wird freigegeben und das Datenbank-Passwort sofort neu gesetzt — die ' +
        'bisherigen Zugangsdaten funktionieren danach nicht mehr.',
      'Die Daten in Ihren Kursschemas bleiben bestehen, bis der Kurs gelöscht wird.',
    ],
    deleteConfirm: 'Konto endgültig löschen? Dieser Schritt kann nicht rückgängig gemacht werden.',
    deleteButton: 'Konto löschen',
  },
  notFound: {
    title: 'Seite nicht gefunden',
    back: 'Zur Übersicht',
  },
  transform: transformDe,
  mddtwr: mddtwrDe,
  diagram: {
    title: 'Modell-Diagramm (UML)',
    intro:
      'Erzeugt aus einem INTERLIS-Modell (.ili) ein UML-Klassendiagramm. Das Modell wird mit ' +
      'ili2c zum Metamodell (IMD16) kompiliert und mit ili2py als Diagramm gezeichnet — dieselbe ' +
      'Struktur, die Sie beim Modellieren (Übung B) von Hand skizzieren.',
    upload: 'Eigenes Modell (.ili) hochladen',
    material: 'Oder ein mitgeliefertes Modell',
    modelsFilter: 'Nur diese Modelle zeichnen (optional)',
    modelsFilterHint:
      'Kommagetrennt, z. B. Ilitown. Leer: die Modelle, die die Datei selbst deklariert — ohne ' +
      'importierte Modelle und ohne die Klassen von INTERLIS selbst. Ein importiertes Modell hier nennen, um es mitzuzeichnen.',
    run: 'Diagramm erzeugen',
    running: 'Diagramm wird erzeugt …',
    empty: 'Wählen Sie ein Modell (.ili) und erzeugen Sie das Diagramm.',
    renderError: 'Das Diagramm konnte nicht dargestellt werden.',
    download: 'Mermaid-Quelltext herunterladen',
    exportAs: (format: string) => `Als ${format} exportieren`,
    exportHint:
      'Der Export wird im hellen Farbschema auf weissem Grund gezeichnet: SVG und PDF bleiben in ' +
      'jeder Grösse scharf, PNG wird in dreifacher Bildschirmgrösse gerechnet.',
    exportFailed: 'Der Export ist fehlgeschlagen.',
    showSource: 'Quelltext anzeigen',
    hideSource: 'Quelltext ausblenden',
  },
  footer: {
    // The copyright of the software — not who runs this instance (that is the imprint).
    copyright: (year: number) => `Software © ${year} Joram Schito · Quellcode unter der`,
    licenseLink: 'MIT-Lizenz',
    disclaimer:
      'Diese Plattform wird für Lehrzwecke ohne jede Gewähr bereitgestellt: keine Zusicherung ' +
      'für Richtigkeit, Vollständigkeit oder Verfügbarkeit, und keine Haftung für Schäden oder ' +
      'Datenverluste, die aus ihrer Nutzung entstehen. Die Nutzung erfolgt auf eigene ' +
      'Verantwortung. Sichern Sie Arbeitsergebnisse, die Sie behalten möchten, selbst.',
  },
  /**
   * API error texts. The API answers in a mix of English and German, so the SPA
   * looks messages up here (see `errorMessage` in lib/api.ts) rather than showing
   * them as sent. `{0}` is replaced by the number or code in the original.
   */
  api: {
    invalidLogin: 'E-Mail oder Passwort ist falsch.',
    accountDisabled: 'Dieses Konto ist deaktiviert.',
    unknownCourse: 'Unbekannter Kurs, oder die Registrierung ist geschlossen.',
    invalidEnrollmentKey: 'Der Kursschlüssel ist falsch.',
    emailTaken: 'Diese E-Mail-Adresse ist bereits registriert.',
    wrongCurrentPassword: 'Das aktuelle Passwort ist falsch.',
    courseExists: 'Den Kurs {0} gibt es bereits.',
    courseNotFound: 'Kurs nicht gefunden oder geschlossen.',
    seatNotFound: 'Platz nicht gefunden.',
    noFreeSeats: 'In diesem Kurs sind keine Plätze mehr frei.',
    sessionExpired: 'Ihre Sitzung ist abgelaufen. Bitte melden Sie sich erneut an.',
    forbidden: 'Dafür fehlen Ihnen die Berechtigungen.',
    fileTooLarge: 'Die Datei überschreitet die Grenze von {0} MB.',
    fileTooLargeGeneric: 'Die Datei ist zu gross.',
    unsupportedFormat: 'Dieses Zielformat wird nicht unterstützt.',
    uploadNotFound: 'Upload nicht gefunden — er wurde möglicherweise nach Ablauf der Frist gelöscht.',
    chooseSource: 'Wählen Sie eine hochgeladene Datei oder einen Kursdatensatz.',
    notTransferFile: 'Nur INTERLIS-Transferdateien (.xtf, .itf, .xml) können validiert werden.',
    materialNotFound: 'Kursdatensatz nicht gefunden.',
    validationRateLimit: 'Mehr als {0} Validierungen pro Stunde. Bitte warten Sie einen Moment.',
    rateLimited: 'Zu viele Versuche. Bitte warten Sie einen Moment.',
    validationNotFound: 'Validierung nicht gefunden.',
    jobNotFound: 'Auftrag nicht gefunden.',
    noOutput: 'Dieser Auftrag hat kein Ergebnis.',
    outputExpired: 'Das Ergebnis wurde nach Ablauf der Aufbewahrungsfrist gelöscht.',
    seatRequired:
      'Beanspruchen Sie zuerst einen Kursplatz — die Datenansichten arbeiten mit Ihren eigenen Schemas.',
    notYourSchema: 'Das ist keines Ihrer Schemas.',
    noSuchGeometryColumn: 'Diese Tabelle hat keine solche Geometriespalte.',
    noGeometryColumn: 'Diese Tabelle hat keine Geometriespalte.',
    serverUnavailable:
      'Der Server ist gerade nicht erreichbar. Bitte versuchen Sie es in einem Moment erneut.',
  },
}

export type Messages = typeof de
