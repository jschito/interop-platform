/**
 * Texte des Blocks «So geht es ohne die Plattform»: der Befehl hinter einem
 * Dienst (ogr2ogr, ili2pg, ilivalidator) und was jede Angabe darin bedeutet.
 *
 * Die Schlüssel unter `explain` vergibt das Backend
 * (backend/app/services/local_commands.py); der Test
 * backend/tests/test_local_commands.py verlangt für jeden Schlüssel einen Text in
 * beiden Sprachen. Wer in services/tools.py eine Angabe ergänzt, ergänzt sie
 * darum auch hier — sonst schlägt der Test fehl.
 */
export type LocalMessages = {
  title: string
  intro: (tool: string, version: string) => string
  show: string
  hide: string
  shellBash: string
  shellPowerShell: string
  copy: string
  copied: string
  incomplete: string
  replaceTitle: string
  placeholders: Record<string, string>
  explainTitle: string
  platformTitle: string
  platformIntro: string
  otherWaysTitle: string
  otherWays: Record<string, string[]>
  docs: string
  download: string
  explain: Record<string, string>
}

export const localDe: LocalMessages = {
  title: 'So geht es ohne die Plattform',
  intro: (tool, version) =>
    `Dieser Dienst ist eine Oberfläche über ${tool} (${version}), ein frei verfügbares ` +
    'Open-Source-Programm. Der Befehl unten tut auf Ihrem eigenen Rechner dasselbe — auch nach ' +
    'dem Kurs.',
  show: 'Befehl für den eigenen Rechner anzeigen',
  hide: 'Befehl ausblenden',
  shellBash: 'Linux · macOS · Git Bash',
  shellPowerShell: 'Windows PowerShell',
  copy: 'Kopieren',
  copied: 'Kopiert',
  incomplete: 'Der Befehl erscheint, sobald das Formular so weit ausgefüllt ist, dass er feststeht.',
  replaceTitle: 'Vor dem Ausführen ersetzen',
  placeholders: {
    '<password>': 'Ihr Datenbankpasswort (Seite «Datenbank-Zugang»)',
    '<model-folder>':
      'der Ordner mit Ihren eigenen .ili-Dateien; weglassen, wenn das Modell in der ' +
      'öffentlichen Modellablage liegt',
    '<file>': 'Ihre Datei',
  },
  explainTitle: 'Was die Angaben bedeuten',
  platformTitle: 'Was die Plattform zusätzlich setzt — und warum',
  platformIntro:
    'Diese Angaben stehen nicht im Befehl oben. Die Plattform fügt sie hinzu, weil sie auf ' +
    'einem öffentlich erreichbaren Server Dateien fremder Personen verarbeitet. Wer selbst ein ' +
    'solches Frontend anbietet, braucht Schranken dieser Art.',
  otherWaysTitle: 'Andere Wege zum gleichen Ziel',
  otherWays: {
    ogr2ogr: [
      'QGIS: Rechtsklick auf die Ebene → Exportieren → Objekte speichern als … — dahinter ' +
        'arbeitet dieselbe Bibliothek (GDAL).',
      'ogr2ogr ist mit QGIS bereits installiert: unter Windows in der «OSGeo4W Shell», sonst ' +
        'im Terminal.',
    ],
    ili2pg: [
      'QGIS-Plugin Model Baker: Der Assistent führt durch Schemaimport, Datenimport und ' +
        'Export und ruft dabei dasselbe Programm (ili2db) auf.',
      'Für eine GeoPackage-Datei statt PostGIS heisst das Programm ili2gpkg; die Angaben ' +
        'sind dieselben, statt der Verbindung steht --dbfile.',
    ],
    ilivalidator: [
      'ilivalidator hat eine eigene Oberfläche: Wird das Programm ohne weitere Angaben ' +
        'gestartet, öffnet sich ein Fenster.',
      'QGIS-Plugin Model Baker: Daten lassen sich dort gegen ihr Modell prüfen.',
    ],
  },
  docs: 'Dokumentation',
  download: 'Programm herunterladen',
  explain: {
    // ---------------------------------------------------------------- ogr2ogr
    'ogr.program':
      'ogr2ogr ist das Konversionsprogramm von GDAL für Vektordaten. Es liest ein Format und ' +
      'schreibt ein anderes.',
    'ogr.f':
      'Das Ausgabeformat, als Name des GDAL-Treibers. Ohne diese Angabe rät ogr2ogr das Format ' +
      'aus der Dateiendung.',
    'ogr.dst': 'Das Ziel, das geschrieben wird. Bei ogr2ogr steht das Ziel vor der Quelle.',
    'ogr.dst_pg':
      'Das Ziel ist eine PostGIS-Datenbank: die Verbindungsangaben Ihres Kursplatzes. Bei ' +
      'ogr2ogr steht das Ziel vor der Quelle.',
    'ogr.src': 'Die Quelle, die gelesen wird.',
    'ogr.layer': 'Nur diese Ebenen der Quelle werden übernommen. Ohne Angabe: alle.',
    'ogr.lco_schema':
      'Eine Option des PostgreSQL-Treibers für neue Ebenen (-lco, layer creation option): das ' +
      'Schema, in das die Tabelle geschrieben wird.',
    'ogr.lco_geometry_name':
      'Der Name der Geometriespalte in der neuen Tabelle. Ohne diese Angabe hiesse sie ' +
      'wkb_geometry.',
    'ogr.nlt':
      'Der Geometrietyp der neuen Ebene. PROMOTE_TO_MULTI macht aus Flächen Multiflächen und ' +
      'aus Linien Multilinien, damit einfache und mehrteilige Objekte in dieselbe Spalte passen.',
    'ogr.overwrite':
      'Eine vorhandene Tabelle gleichen Namens wird gelöscht und neu angelegt. Ohne diese ' +
      'Angabe scheitert der zweite Lauf.',
    'ogr.s_srs':
      'Das Koordinatensystem der Quelle — nötig, wenn die Datei keines nennt oder ein falsches.',
    'ogr.t_srs': 'Das Koordinatensystem des Ziels: die Koordinaten werden umgerechnet.',
    'ogr.skipfailures':
      'Ein fehlerhaftes Objekt wird übersprungen, statt die Konversion abzubrechen; was ' +
      'übersprungen wurde, steht im Protokoll. Wo die Daten vollständig sein müssen, lässt man ' +
      'die Angabe weg.',
    'ogr.config':
      'Verbietet GDAL jeden Zugriff aufs Netz: Eine hochgeladene Datei darf nichts nachladen. ' +
      'Mit eigenen Dateien auf dem eigenen Rechner braucht es das nicht.',
    'ogr.if':
      'Lässt nur diese Eingabeformate zu. Ohne die Liste könnte eine präparierte Datei (etwa ' +
      'ein VRT) GDAL dazu bringen, andere Dateien des Servers zu lesen.',

    // ------------------------------------------------------------------- Java
    'java.program':
      'ili2pg und ilivalidator sind Java-Programme. Es braucht eine Java-Laufzeit (Version 8 ' +
      'oder neuer), aber keine Installation des Programms selbst.',

    // ----------------------------------------------------------------- ili2pg
    'ili2pg.jar':
      'Die Programmdatei von ili2pg aus dem heruntergeladenen ZIP. ili2pg ist die Variante von ' +
      'ili2db für PostGIS.',
    'ili2pg.connection':
      'Die Verbindung zur Datenbank: Host, Port, Datenbank, Benutzer und Passwort Ihres ' +
      'Kursplatzes.',
    'ili2pg.dbschema': 'Das Datenbankschema, in dem die Tabellen des Modells liegen.',
    'ili2pg.modeldir':
      'Wo ili2pg die Modelle (.ili) sucht, durch Strichpunkt getrennt: ein eigener Ordner, ' +
      '%ILI_FROM_DB für die Modelle, die beim Schemaimport in der Datenbank abgelegt wurden, ' +
      'und die öffentliche Modellablage models.interlis.ch.',
    'ili2pg.schemaimport':
      'Die Funktion: aus dem Modell die Tabellenstruktur anlegen, noch ohne Daten.',
    'ili2pg.import':
      'Die Funktion: Daten aus einer Transferdatei in ein vorhandenes Schema einlesen.',
    'ili2pg.export': 'Die Funktion: Daten aus der Datenbank als Transferdatei schreiben.',
    'ili2pg.importTid':
      'Die Transferkennungen (TID) der Datei werden in die Spalte t_ili_tid übernommen, damit ' +
      'die Objekte beim Export ihre Kennung behalten.',
    'ili2pg.dataset':
      'Der Name, unter dem diese Lieferung in der Datenbank geführt wird. Über ihn lässt sie ' +
      'sich später ersetzen, löschen oder einzeln exportieren.',
    'ili2pg.models': 'Der Name des INTERLIS-Modells; mehrere werden mit Strichpunkt getrennt.',
    'ili2pg.coalesceCatalogueRef':
      'Verweise auf Katalogeinträge (CHBase) werden zu einer einfachen Fremdschlüsselspalte ' +
      'statt zu einer eigenen Zwischentabelle.',
    'ili2pg.createNumChecks':
      'Die Wertebereiche von Zahlen im Modell werden zu CHECK-Bedingungen in der Datenbank.',
    'ili2pg.createUnique':
      'Die UNIQUE-Bedingungen des Modells werden zu UNIQUE-Bedingungen in der Datenbank.',
    'ili2pg.createFk':
      'Beziehungen werden zu Fremdschlüsseln, mit einem Index auf jeder Fremdschlüsselspalte.',
    'ili2pg.coalesceMulti':
      'Die Strukturen MultiSurface, MultiLine und MultiPoint werden zu je einer ' +
      'Multi-Geometriespalte statt zu Untertabellen.',
    'ili2pg.coalesceArray':
      'Strukturattribute, die im Modell als Array gekennzeichnet sind, werden zu einer ' +
      'Array-Spalte.',
    'ili2pg.beautifyEnumDispName':
      'In den Anzeigetexten der Aufzählungen werden Unterstriche durch Leerzeichen ersetzt.',
    'ili2pg.createGeomIdx': 'Jede Geometriespalte erhält einen räumlichen Index.',
    'ili2pg.createMetaInfo':
      'Zusätzliche Tabellen mit Angaben aus dem Modell, etwa Beschreibungen und Einheiten. ' +
      'Model Baker liest sie, um Formulare aufzubauen.',
    'ili2pg.expandMultilingual':
      'Mehrsprachige Texte (CHBase MultilingualText) werden zu einer Spalte pro Sprache statt ' +
      'zu einer Untertabelle.',
    'ili2pg.createTypeConstraint':
      'Die Spalte t_type, die bei Vererbung die Klasse eines Objekts nennt, erhält eine ' +
      'CHECK-Bedingung mit den zulässigen Klassen.',
    'ili2pg.createEnumTabsWithId':
      'Für jede Aufzählung entsteht eine Tabelle mit eigener Kennung (t_id); die Attribute ' +
      'verweisen per Fremdschlüssel darauf.',
    'ili2pg.createTidCol':
      'Jede Tabelle erhält die Spalte t_ili_tid für die Transferkennung (TID) der Objekte.',
    'ili2pg.smart2Inheritance':
      'Die Abbildung der Vererbung: Abstrakte Klassen erhalten keine eigene Tabelle; ihre ' +
      'Attribute stehen in den Tabellen der konkreten Unterklassen.',
    'ili2pg.strokeArcs': 'Kreisbögen werden beim Import in kurze gerade Stücke zerlegt.',
    'ili2pg.createBasketCol':
      'Jede Tabelle erhält die Spalte t_basket: Sie sagt, zu welchem Behälter (Basket) und ' +
      'damit zu welcher Lieferung ein Objekt gehört. Voraussetzung für --dataset.',
    'ili2pg.defaultSrs':
      'Das Koordinatensystem der Geometriespalten, als EPSG-Code (2056 ist LV95).',
    'ili2pg.scripts': 'Kein SQL-Skript vor oder nach dem Lauf (NULL).',
    'ili2pg.createNlsTab':
      'Eine Hilfstabelle mit den Bezeichnungen der Modellelemente in mehreren Sprachen, für ' +
      'übersetzte Modelle.',
    'ili2pg.iliMetaAttrs': 'Keine zusätzliche Datei mit Metaattributen (NULL).',
    'ili2pg.file':
      'Die Transferdatei (.xtf, .itf oder .xml): beim Import die Quelle, beim Export das Ziel.',

    // ----------------------------------------------------------- ilivalidator
    'iliv.heap':
      'Der Arbeitsspeicher, den Java höchstens belegen darf. Für grosse Dateien erhöhen.',
    'iliv.jar': 'Die Programmdatei von ilivalidator aus dem heruntergeladenen ZIP.',
    'iliv.modeldir':
      'Wo ilivalidator die Modelle (.ili) sucht, durch Strichpunkt getrennt: ein eigener ' +
      'Ordner und die öffentliche Modellablage. Welches Modell gilt, steht im Kopf der ' +
      'Transferdatei.',
    'iliv.log': 'Der Prüfbericht wird zusätzlich in diese Textdatei geschrieben.',
    'iliv.models': 'Gegen dieses Modell prüfen statt gegen das im Dateikopf genannte.',
    'iliv.config':
      'Eine Konfigurationsdatei, die einzelne Prüfungen abschwächt oder ausschaltet.',
    'iliv.file': 'Die Transferdatei, die geprüft wird.',
  },
}
