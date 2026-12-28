/**
 * Dank und Quellen — wem die Plattform ihre Grundlagen verdankt.
 *
 * Die Seite nennt Personen und Stellen beim Namen. Deshalb gilt für jede Zeile:
 * nur was belegt ist. Die Zuschreibungen im Abschnitt «Semantische
 * Transformation» folgen den Quellenangaben im Code (backend/app/services/umlt)
 * und der Literaturliste in credits.ts; wer hier etwas ändert, ändert es auch in
 * credits.en.ts und in ACKNOWLEDGEMENTS.md.
 */

export type CreditEntry = {
  /** Person, Stelle, Projekt oder Werkzeug. */
  name: string
  /** Einordnung in einer Zeile: Institution, Jahr, Rolle. */
  detail?: string
  text: string
  url?: string
}

export type CreditSection = {
  id: string
  title: string
  intro?: string
  entries: CreditEntry[]
  /** Hinweis am Ende des Abschnitts. */
  note?: string
}

export type CreditsMessages = {
  navLabel: string
  title: string
  lead: string
  sections: CreditSection[]
  literatureTitle: string
  literatureIntro: string
  sourceTitle: string
  sourceText: string
  sourceLink: string
  missingTitle: string
  missingText: string
  issuesLink: string
  backToApp: string
  backToLogin: string
}

export const creditsDe: CreditsMessages = {
  navLabel: 'Dank',
  title: 'Dank und Quellen',
  lead:
    'Diese Plattform steht auf der Arbeit vieler. Der eigene Code verbindet Normen, ' +
    'Forschungsergebnisse, Werkzeuge, Daten und Unterrichtsmaterial, die andere geschaffen und ' +
    'offen zugänglich gemacht haben. Diese Seite nennt sie – als Dank, und damit nachvollziehbar ' +
    'bleibt, woher was stammt.',

  sections: [
    {
      id: 'interlis',
      title: 'INTERLIS und der modellbasierte Ansatz',
      entries: [
        {
          name: 'INTERLIS',
          detail: 'KOGIS, Bundesamt für Landestopografie swisstopo',
          text:
            'INTERLIS ist die Schweizer Norm, um Geodaten präzise zu beschreiben und systemneutral ' +
            'auszutauschen (SN 612030 und SN 612031). Sie trennt das konzeptionelle Modell vom ' +
            'Transferformat – der Gedanke, auf dem jede Seite dieser Plattform aufbaut. Norm, ' +
            'Referenzhandbuch, die Modellablage models.interlis.ch und die offiziellen ' +
            'Testdatensätze werden von der Koordinationsstelle KOGIS gepflegt.',
          url: 'https://www.interlis.ch',
        },
        {
          name: 'INTERLIS-GML',
          detail: 'Claude Eisenhut, 2010 · eCH-0118',
          text:
            'Das Beispielmodell der Übungen C.1 und C.5 stammt aus der Spezifikation «INTERLIS 2 – ' +
            'GML 3.2 Mapping» von Claude Eisenhut. Die Kodierungsregeln sind als eCH-0118 genormt; ' +
            'nach ihnen schreibt die Plattform das Ergebnis einer Transformation als GML.',
        },
      ],
    },
    {
      id: 'transformation',
      title: 'Semantische Transformation: UMLT und mdWFS',
      intro:
        'Die Seiten «Semantische Transformation» und «Full MDDTWR» setzen ein Verfahren um, das ' +
        'andere erdacht, spezifiziert und erprobt haben. Vom damaligen Prototyp ist kein Code ' +
        'öffentlich; die Umsetzung hier ist aus den veröffentlichten Arbeiten neu aufgebaut.',
      entries: [
        {
          name: 'Projekt mdWFS',
          detail: 'ETH Zürich und Technische Universität München, 2006–2011',
          text:
            'Das Forschungsprojekt «Model-driven approach for accessing distributed spatial data ' +
            'using Web Services – demonstrated for cross-border GIS applications» entstand im ' +
            'Auftrag des deutschen Bundesamts für Kartographie und Geodäsie (BKG) und des ' +
            'Bundesamts für Landestopografie swisstopo, am Institut für Geodäsie und ' +
            'Photogrammetrie der ETH Zürich und an der Technischen Universität München ' +
            '(Projektleitung dort: Prof. Matthäus Schilcher). Aus ihm stammen die ' +
            'Transformationssprache UMLT und der modellbasierte Web Feature Service (mdWFS). Als ' +
            'Autorinnen und Autoren der Schlussberichte und Publikationen sind genannt: Alessandro ' +
            'Carosio, Andreas Donaubauer, Astrid Fichtinger, Hans Rudolf Gnägi, Stefan Henrich, ' +
            'Tatjana Kutzner, Andreas Morf, Matthäus Schilcher, Peter Staub und Florian Straub.',
          url: 'https://www.asg.ed.tum.de/en/gis/projects/completed-projects/mdwfs',
        },
        {
          name: 'Peter Staub',
          detail: 'Dissertation ETH Zürich, 2009',
          text:
            'Seine Dissertation beschreibt das operationelle Verfahren: die Grammatik von UMLT, ' +
            'das Metamodell, die Regeln für Objektidentifikatoren und Beziehungen und die ' +
            'Schnittstelle des mdWFS mit ihrem Schema. Der Transformationsteil dieser Plattform ist ' +
            'danach gebaut; das Transformationsmodell aus Anhang F der Arbeit wird unverändert ' +
            'gelesen – das ist einer der Tests. Aus ihr stammt auch die Einsicht, dass eine ' +
            'semantische Transformation im Allgemeinen weder vollständig noch umkehrbar ist; der ' +
            'Bericht nach jeder Transformation macht sie sichtbar.',
        },
        {
          name: 'Astrid Fichtinger',
          detail: 'Dissertation Technische Universität München, 2011',
          text:
            'Aus ihrer Arbeit stammen der Funktionskatalog der Transformationssprache und die ' +
            'vollständige Wiedergabe der Grammatik; danach sind die Funktionen der Plattform ' +
            'umgesetzt.',
        },
        {
          name: 'Andreas Donaubauer, Florian Straub und Matthäus Schilcher',
          detail: 'AGILE-Konferenz, 2007',
          text:
            'Das Konzept des mdWFS: ein Web Feature Service, der nicht Feature Types, sondern ' +
            'konzeptionelle Modelle anbietet und die Transformation auf dieser Ebene als Dienst ' +
            'ausführt.',
        },
        {
          name: 'Tatjana Kutzner',
          detail: 'Dissertation Technische Universität München, 2016',
          text:
            'Ihre Arbeit zur modellgetriebenen Transformation auf der Grundlage von UML-Profilen ' +
            'ist die zweite Quelle für das Metamodell, in dem die Plattform Abbildungsregeln als ' +
            'XMI austauscht.',
        },
        {
          name: 'Peter Staub, Hans Rudolf Gnägi und Andreas Morf',
          detail: 'Transactions in GIS, 2008',
          text:
            'Der Ansatz, semantische Interoperabilität durch Transformationen zwischen ' +
            'konzeptionellen Modellen herzustellen, ist in ihrem gemeinsamen Artikel beschrieben.',
        },
      ],
      note:
        'Die Umsetzung auf dieser Plattform ist eigenständig; keine der genannten Personen hat sie ' +
        'geprüft oder autorisiert. Wo sie vom Prototyp von 2009 abweicht, steht in der ' +
        'Dokumentation. Fehler gehen auf unsere Rechnung.',
    },
    {
      id: 'tools',
      title: 'Werkzeuge, die hier laufen',
      intro:
        'Jeder Auftrag ist der Aufruf eines Werkzeugs, das andere entwickelt haben und frei zur ' +
        'Verfügung stellen. Die Plattform zeigt den Befehl dahinter – damit er auch auf dem ' +
        'eigenen Rechner läuft.',
      entries: [
        {
          name: 'ili2db (ili2pg, ili2gpkg), ilivalidator und ili2c',
          detail: 'Claude Eisenhut, Eisenhut Informatik AG',
          text:
            'Der INTERLIS-Compiler, der Import und Export in Datenbanken und der Validator sind die ' +
            'Werkzeuge, mit denen in der Schweiz mit INTERLIS gearbeitet wird. Ohne sie gäbe es ' +
            'hier weder den Import noch die Validierung noch die Transformation. Sie sind freie ' +
            'Software unter der LGPL.',
          url: 'https://github.com/claeis',
        },
        {
          name: 'GDAL/OGR',
          detail: 'OSGeo und die GDAL-Beitragenden',
          text: 'Die Formatkonversion der Seite «Konversion» ist ogr2ogr, unverändert.',
          url: 'https://gdal.org',
        },
        {
          name: 'PostgreSQL und PostGIS',
          text:
            'Die Datenbank, in der jeder Kursplatz seine eigenen Schemas hat und mit der sich QGIS ' +
            'direkt verbindet.',
          url: 'https://postgis.net',
        },
        {
          name: 'ili2py',
          text:
            'Liest das kompilierte Modell (IlisMeta16) und liefert die Grundlage für das ' +
            'Klassendiagramm der Seite «Modell-Diagramm».',
          url: 'https://rudert-geoinformatik.github.io/ili2py',
        },
        {
          name: 'Ontop und Apache Jena Fuseki',
          detail: 'Freie Universität Bozen · Apache Software Foundation',
          text:
            'Der Wissensgraph der Seite «Linked Data» in zwei Formen: virtuell über PostGIS (Ontop) ' +
            'und materialisiert in einem Triple Store mit GeoSPARQL (Fuseki).',
        },
        {
          name: 'QGIS und Model Baker',
          detail: 'QGIS-Projekt · OPENGIS.ch und die Model-Baker-Gemeinschaft',
          text:
            'Nicht Teil der Plattform, aber Teil des Kurses: Was hier ili2pg im Browser ausführt, ' +
            'geschieht in QGIS mit Model Baker – derselbe Import, auf dem eigenen Rechner.',
          url: 'https://opengisch.github.io/QgisModelBaker',
        },
        {
          name: 'Weboberfläche und Server',
          text:
            'React, Mantine, MapLibre GL JS, Mermaid, TanStack Query, Vite, Papa Parse, jsPDF und ' +
            'Tabler Icons; FastAPI, Pydantic, asyncpg, RDFLib und Shapely; Traefik, nginx und ' +
            'Docker. Die vollständige Liste mit Versionen und Lizenzen steht in der Datei ' +
            'THIRD_PARTY_NOTICES.md des Quellcodes.',
        },
      ],
    },
    {
      id: 'data',
      title: 'Daten und Dienste',
      intro:
        'Die Übungen arbeiten mit echten, öffentlich zugänglichen Daten und Diensten. Sie gehören ' +
        'den genannten Stellen und stehen unter deren Nutzungsbedingungen, nicht unter der Lizenz ' +
        'dieser Software.',
      entries: [
        {
          name: 'Bundesamt für Kultur (BAK)',
          text:
            'ISOS, das Bundesinventar der schützenswerten Ortsbilder der Schweiz von nationaler ' +
            'Bedeutung, mit seinem Datenmodell.',
          url: 'https://www.bak.admin.ch/isos',
        },
        {
          name: 'Bundesamt für Bevölkerungsschutz (BABS)',
          text: 'Das Kulturgüterschutzinventar (KGS) mit seinem Datenmodell.',
          url: 'https://www.babs.admin.ch/de/aufgabenbabs/kgs/inventar.html',
        },
        {
          name: 'Bundesamt für Landestopografie swisstopo',
          text:
            'Die Kartendienste von geo.admin.ch (WMS, WMTS), das Gewässernetz aus swissTLM3D, die ' +
            'Modellablage models.geo.admin.ch und die Näherungsformeln für die Umrechnung der ' +
            'Landeskoordinaten.',
          url: 'https://www.geo.admin.ch',
        },
        {
          name: 'Kantone',
          detail: 'geodienste.ch (KGK) · Kanton Zürich',
          text:
            'Die Dienste der amtlichen Vermessung auf geodienste.ch und die WMS- und WFS-Dienste ' +
            'des Kantons Zürich für die Übungen zu OGC-Diensten.',
        },
        {
          name: 'Stadt Zürich',
          text: 'Der Datensatz der Bauernhofläden (Open Data, CC0) – Quelle: Stadt Zürich.',
        },
        {
          name: 'Bundesamt für Kartographie und Geodäsie (BKG)',
          text: 'Höhenmodell (WCS) und Karte TopPlus (WMS) für die Übungen zu OGC-Diensten.',
        },
        {
          name: 'OpenStreetMap',
          text:
            'Die Hintergrundkarte: © OpenStreetMap-Mitwirkende, Open Database License. Für die ' +
            'WMS-Übung zusätzlich der OSM-Dienst von terrestris.',
          url: 'https://www.openstreetmap.org/copyright',
        },
        {
          name: 'Wikidata',
          text: 'Der offene Wissensgraph der SPARQL-Übungen (CC0).',
          url: 'https://www.wikidata.org',
        },
      ],
    },
    {
      id: 'teaching',
      title: 'Unterricht',
      entries: [
        {
          name: 'Vorlesung «Interoperability of GIS»',
          detail: 'ETH Zürich, Institut für Kartografie und Geoinformation',
          text:
            'Für diese Lehrveranstaltung ist die Plattform entstanden. Die Übungsserien, die ' +
            'Beispielmodelle (Ilitown, Police Buildings, Zone Plan) und die Fragen dahinter sind ' +
            'über viele Jahrgänge gewachsen – Dank an alle, die sie aufgebaut und unterrichtet ' +
            'haben.',
        },
        {
          name: 'Claude Eisenhut',
          detail: 'INTERLIS-Kurs',
          text:
            'Das Beispiel GINA – zwei Modelle und die Daten eines Zonenplans – stammt aus seinem ' +
            'INTERLIS-Kurs und wird mit seiner Erlaubnis im Unterricht verwendet. Die englischen ' +
            'Fassungen der Übungen F.3 und F.4 sind davon abgeleitet.',
        },
        {
          name: 'Studierende, Kolleginnen und Kollegen',
          text:
            'Wer die Plattform im Kurs benutzt, Fehler gemeldet, nachgefragt und kritisch ' +
            'gegengelesen hat, hat sie besser gemacht.',
        },
      ],
    },
  ],

  literatureTitle: 'Literatur',
  literatureIntro: 'Die Arbeiten, auf die sich der Abschnitt zur semantischen Transformation stützt.',

  sourceTitle: 'Quellcode',
  sourceText:
    'Der Quellcode der Plattform ist frei verfügbar unter der MIT-Lizenz. Wer will, betreibt eine ' +
    'eigene Kopie – für einen Kurs, ein Amt oder zum Ausprobieren auf dem eigenen Rechner.',
  sourceLink: 'Zum Quellcode',

  missingTitle: 'Jemand fehlt?',
  missingText:
    'Wer hier fehlt oder nicht richtig genannt ist, meldet sich bitte über {issues} – wir ' +
    'berichtigen es gern.',
  issuesLink: 'GitHub (Issues)',

  backToApp: 'Zurück zur Anwendung',
  backToLogin: 'Zur Anmeldung',
}
