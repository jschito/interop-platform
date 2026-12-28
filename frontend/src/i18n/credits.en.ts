import type { CreditsMessages } from './credits.de'

/**
 * Acknowledgements — the English version of credits.de.ts. Same sections, same
 * entries, same order; whoever changes one changes the other, and
 * ACKNOWLEDGEMENTS.md in the repository root.
 */
export const creditsEn: CreditsMessages = {
  navLabel: 'Acknowledgements',
  title: 'Acknowledgements and sources',
  lead:
    'This platform stands on the work of many. Its own code connects standards, research, tools, ' +
    'data and teaching material that others created and made openly available. This page names ' +
    'them — to say thank you, and so that it stays clear where each part comes from.',

  sections: [
    {
      id: 'interlis',
      title: 'INTERLIS and the model-driven approach',
      entries: [
        {
          name: 'INTERLIS',
          detail: 'KOGIS, Federal Office of Topography swisstopo',
          text:
            'INTERLIS is the Swiss standard for describing geodata precisely and exchanging it ' +
            'independently of any system (SN 612030 and SN 612031). It separates the conceptual ' +
            'model from the transfer format — the idea every page of this platform builds on. The ' +
            'standard, the reference manual, the model repository models.interlis.ch and the ' +
            'official test datasets are maintained by the coordination office KOGIS.',
          url: 'https://www.interlis.ch',
        },
        {
          name: 'INTERLIS-GML',
          detail: 'Claude Eisenhut, 2010 · eCH-0118',
          text:
            'The example model of exercises C.1 and C.5 comes from the specification “INTERLIS 2 – ' +
            'GML 3.2 Mapping” by Claude Eisenhut. The encoding rules are standardised as eCH-0118; ' +
            'the platform follows them when it writes the result of a transformation as GML.',
        },
      ],
    },
    {
      id: 'transformation',
      title: 'Semantic transformation: UMLT and mdWFS',
      intro:
        'The pages “Semantic transformation” and “Full MDDTWR” implement a method that others ' +
        'conceived, specified and tested. No code of the original prototype is public; the ' +
        'implementation here is rebuilt from the published work.',
      entries: [
        {
          name: 'The mdWFS project',
          detail: 'ETH Zurich and Technical University of Munich, 2006–2011',
          text:
            'The research project “Model-driven approach for accessing distributed spatial data ' +
            'using Web Services – demonstrated for cross-border GIS applications” was carried out ' +
            'on behalf of the German Federal Agency for Cartography and Geodesy (BKG) and the Swiss ' +
            'Federal Office of Topography swisstopo, at the Institute of Geodesy and Photogrammetry ' +
            'of ETH Zurich and at the Technical University of Munich (project leader there: Prof. ' +
            'Matthäus Schilcher). The transformation language UMLT and the model-driven Web Feature ' +
            'Service (mdWFS) come from it. The authors named on its final reports and publications ' +
            'are Alessandro Carosio, Andreas Donaubauer, Astrid Fichtinger, Hans Rudolf Gnägi, ' +
            'Stefan Henrich, Tatjana Kutzner, Andreas Morf, Matthäus Schilcher, Peter Staub and ' +
            'Florian Straub.',
          url: 'https://www.asg.ed.tum.de/en/gis/projects/completed-projects/mdwfs',
        },
        {
          name: 'Peter Staub',
          detail: 'Doctoral thesis, ETH Zurich, 2009',
          text:
            'His thesis describes the operational method: the grammar of UMLT, the metamodel, the ' +
            'rules for object identifiers and associations, and the interface of the mdWFS with its ' +
            'schema. The transformation part of this platform is built from it; the transformation ' +
            'model printed in its appendix F is read unchanged — that is one of the tests. The ' +
            'insight that a semantic transformation is in general neither complete nor reversible ' +
            'is his as well; the report after every transformation makes it visible.',
        },
        {
          name: 'Astrid Fichtinger',
          detail: 'Doctoral thesis, Technical University of Munich, 2011',
          text:
            'Her thesis is the source of the function catalogue of the transformation language and ' +
            'reproduces the grammar in full; the functions of the platform are implemented from it.',
        },
        {
          name: 'Andreas Donaubauer, Florian Straub and Matthäus Schilcher',
          detail: 'AGILE conference, 2007',
          text:
            'The concept of the mdWFS: a Web Feature Service that offers conceptual models instead ' +
            'of feature types and carries out the transformation at that level, as a service.',
        },
        {
          name: 'Tatjana Kutzner',
          detail: 'Doctoral thesis, Technical University of Munich, 2016',
          text:
            'Her thesis on model-driven transformation based on UML profiles is the second source ' +
            'for the metamodel in which the platform exchanges mapping rules as XMI.',
        },
        {
          name: 'Peter Staub, Hans Rudolf Gnägi and Andreas Morf',
          detail: 'Transactions in GIS, 2008',
          text:
            'The approach of achieving semantic interoperability through transformations between ' +
            'conceptual models is described in their joint article.',
        },
      ],
      note:
        'The implementation on this platform is independent; none of the people named has reviewed ' +
        'or endorsed it. Where it differs from the prototype of 2009 is described in the ' +
        'documentation. Mistakes are ours.',
    },
    {
      id: 'tools',
      title: 'The tools that run here',
      intro:
        'Every job is a call of a tool that others wrote and make freely available. The platform ' +
        'shows the command behind it — so that it runs on your own machine as well.',
      entries: [
        {
          name: 'ili2db (ili2pg, ili2gpkg), ilivalidator and ili2c',
          detail: 'Claude Eisenhut, Eisenhut Informatik AG',
          text:
            'The INTERLIS compiler, the import into and export from databases, and the validator ' +
            'are the tools INTERLIS is worked with in Switzerland. Without them there would be no ' +
            'import, no validation and no transformation here. They are free software under the ' +
            'LGPL.',
          url: 'https://github.com/claeis',
        },
        {
          name: 'GDAL/OGR',
          detail: 'OSGeo and the GDAL contributors',
          text: 'The format conversion of the page “Conversion” is ogr2ogr, unchanged.',
          url: 'https://gdal.org',
        },
        {
          name: 'PostgreSQL and PostGIS',
          text:
            'The database in which every seat has its own schemas and to which QGIS connects ' +
            'directly.',
          url: 'https://postgis.net',
        },
        {
          name: 'ili2py',
          text:
            'Reads the compiled model (IlisMeta16) and provides the basis for the class diagram of ' +
            'the page “Model diagram”.',
          url: 'https://rudert-geoinformatik.github.io/ili2py',
        },
        {
          name: 'Ontop and Apache Jena Fuseki',
          detail: 'Free University of Bozen-Bolzano · Apache Software Foundation',
          text:
            'The knowledge graph of the page “Linked data” in two forms: virtual over PostGIS ' +
            '(Ontop) and materialised in a triple store with GeoSPARQL (Fuseki).',
        },
        {
          name: 'QGIS and Model Baker',
          detail: 'The QGIS project · OPENGIS.ch and the Model Baker community',
          text:
            'Not part of the platform, but part of the course: what ili2pg does here in the browser ' +
            'happens in QGIS with Model Baker — the same import, on your own machine.',
          url: 'https://opengisch.github.io/QgisModelBaker',
        },
        {
          name: 'Web interface and server',
          text:
            'React, Mantine, MapLibre GL JS, Mermaid, TanStack Query, Vite, Papa Parse, jsPDF and ' +
            'Tabler Icons; FastAPI, Pydantic, asyncpg, RDFLib and Shapely; Traefik, nginx and ' +
            'Docker. The complete list with versions and licences is in the file ' +
            'THIRD_PARTY_NOTICES.md of the source code.',
        },
      ],
    },
    {
      id: 'data',
      title: 'Data and services',
      intro:
        'The exercises work with real, publicly available data and services. They belong to the ' +
        'bodies named and are subject to their terms of use, not to the licence of this software.',
      entries: [
        {
          name: 'Federal Office of Culture (FOC)',
          text:
            'ISOS, the Federal Inventory of Swiss Heritage Sites of national importance, with its ' +
            'data model.',
          url: 'https://www.bak.admin.ch/isos',
        },
        {
          name: 'Federal Office for Civil Protection (FOCP)',
          text:
            'The Swiss inventory of cultural property of national and regional significance (KGS) ' +
            'with its data model.',
          url: 'https://www.babs.admin.ch/de/aufgabenbabs/kgs/inventar.html',
        },
        {
          name: 'Federal Office of Topography swisstopo',
          text:
            'The map services of geo.admin.ch (WMS, WMTS), the water network of swissTLM3D, the ' +
            'model repository models.geo.admin.ch and the approximate formulas for converting ' +
            'Swiss national coordinates.',
          url: 'https://www.geo.admin.ch',
        },
        {
          name: 'Cantons',
          detail: 'geodienste.ch (KGK) · Canton of Zurich',
          text:
            'The cadastral surveying services on geodienste.ch and the WMS and WFS services of the ' +
            'Canton of Zurich for the exercises on OGC services.',
        },
        {
          name: 'City of Zurich',
          text: 'The farm shop dataset (open data, CC0) — source: Stadt Zürich.',
        },
        {
          name: 'Federal Agency for Cartography and Geodesy (BKG), Germany',
          text: 'Elevation model (WCS) and the TopPlus map (WMS) for the exercises on OGC services.',
        },
        {
          name: 'OpenStreetMap',
          text:
            'The basemap: © OpenStreetMap contributors, Open Database License. For the WMS ' +
            'exercise also the OSM service of terrestris.',
          url: 'https://www.openstreetmap.org/copyright',
        },
        {
          name: 'Wikidata',
          text: 'The open knowledge graph of the SPARQL exercises (CC0).',
          url: 'https://www.wikidata.org',
        },
      ],
    },
    {
      id: 'teaching',
      title: 'Teaching',
      entries: [
        {
          name: 'The course “Interoperability of GIS”',
          detail: 'ETH Zurich, Institute of Cartography and Geoinformation',
          text:
            'The platform was built for this course. Its exercise series, the example models ' +
            '(Ilitown, Police Buildings, Zone Plan) and the questions behind them have grown over ' +
            'many years — thanks to everyone who built them up and taught them.',
        },
        {
          name: 'Claude Eisenhut',
          detail: 'INTERLIS course',
          text:
            'The GINA example — two models and the data of a zoning plan — comes from his INTERLIS ' +
            'course and is used in teaching with his permission. The English versions in exercises ' +
            'F.3 and F.4 are derived from it.',
        },
        {
          name: 'Students and colleagues',
          text:
            'Everyone who used the platform in class, reported errors, asked questions and read ' +
            'critically made it better.',
        },
      ],
    },
  ],

  literatureTitle: 'Literature',
  literatureIntro: 'The work the section on semantic transformation relies on.',

  sourceTitle: 'Source code',
  sourceText:
    'The source code of the platform is freely available under the MIT licence. Anyone may run ' +
    'their own copy — for a course, an agency, or to try it out on their own machine.',
  sourceLink: 'To the source code',

  missingTitle: 'Someone missing?',
  missingText:
    'If someone is missing here or not named correctly, please tell us on {issues} — we will gladly ' +
    'correct it.',
  issuesLink: 'GitHub (issues)',

  backToApp: 'Back to the application',
  backToLogin: 'To the sign-in page',
}
