# Acknowledgements

This platform stands on the work of many. Its own code connects standards, research,
tools, data and teaching material that others created and made openly available. This
file names them — to say thank you, and so that it stays clear where each part comes from.

The same list is on the platform itself, in German and English, at `/danksagung`
(`frontend/src/i18n/credits.*.ts`). Whoever changes one changes the other.

Someone missing, or not named correctly? Please open an
[issue](https://github.com/jschito/interop-platform/issues) — it will be corrected gladly.

## INTERLIS and the model-driven approach

**INTERLIS** — *KOGIS, Federal Office of Topography swisstopo.*
The Swiss standard for describing geodata precisely and exchanging it independently of
any system (SN 612030 and SN 612031). It separates the conceptual model from the transfer
format — the idea every page of this platform builds on. The standard, the reference
manual, the model repository `models.interlis.ch` and the official test datasets are
maintained by the coordination office KOGIS. <https://www.interlis.ch>

**INTERLIS-GML** — *Claude Eisenhut, 2010 · eCH-0118.*
The example model of exercises C.1 and C.5 comes from the specification "INTERLIS 2 –
GML 3.2 Mapping" by Claude Eisenhut. The encoding rules are standardised as eCH-0118; the
platform follows them when it writes the result of a transformation as GML.

## Semantic transformation: UMLT and mdWFS

The pages *Semantic transformation* and *Full MDDTWR* implement a method that others
conceived, specified and tested. No code of the original prototype is public; the
implementation here (`backend/app/services/umlt/`) is rebuilt from the published work.

**The mdWFS project** — *ETH Zurich and Technical University of Munich, 2006–2011.*
The research project "Model-driven approach for accessing distributed spatial data using
Web Services – demonstrated for cross-border GIS applications" was carried out on behalf
of the German Federal Agency for Cartography and Geodesy (BKG) and the Swiss Federal
Office of Topography swisstopo, at the Institute of Geodesy and Photogrammetry of ETH
Zurich and at the Technical University of Munich (project leader there: Prof. Matthäus
Schilcher). The transformation language UMLT and the model-driven Web Feature Service
(mdWFS) come from it. The authors named on its final reports and publications are
Alessandro Carosio, Andreas Donaubauer, Astrid Fichtinger, Hans Rudolf Gnägi, Stefan
Henrich, Tatjana Kutzner, Andreas Morf, Matthäus Schilcher, Peter Staub and Florian
Straub. <https://www.asg.ed.tum.de/en/gis/projects/completed-projects/mdwfs>

**Peter Staub** — *doctoral thesis, ETH Zurich, 2009.*
His thesis describes the operational method: the grammar of UMLT (ch. 5.3.3), the
metamodel (fig. 5.7), the rules for object identifiers and associations (ch. 5.4.3), and
the interface of the mdWFS with its schema `mdwfs.xsd` (appendix D). The transformation
part of this platform is built from it; the transformation model printed in its
appendix F is read unchanged — that is one of the tests
(`backend/tests/fixtures/umlt/staub_2009_appendix_f.ilit`). The insight that a semantic
transformation is in general neither complete nor reversible is his as well; the report
after every transformation makes it visible.

**Astrid Fichtinger** — *doctoral thesis, Technical University of Munich, 2011.*
Her thesis is the source of the function catalogue of the transformation language
(table 12) and reproduces the grammar in full (appendix C); the functions of the platform
are implemented from it.

**Andreas Donaubauer, Florian Straub and Matthäus Schilcher** — *AGILE conference, 2007.*
The concept of the mdWFS: a Web Feature Service that offers conceptual models instead of
feature types and carries out the transformation at that level, as a service.

**Tatjana Kutzner** — *doctoral thesis, Technical University of Munich, 2016.*
Her thesis on model-driven transformation based on UML profiles is the second source for
the metamodel in which the platform exchanges mapping rules as XMI.

**Peter Staub, Hans Rudolf Gnägi and Andreas Morf** — *Transactions in GIS, 2008.*
The approach of achieving semantic interoperability through transformations between
conceptual models is described in their joint article.

> The implementation on this platform is independent; none of the people named has
> reviewed or endorsed it. Where it differs from the prototype of 2009 is described in
> [`docs/ARCHITECTURE.md §5.4`](docs/ARCHITECTURE.md) and at the top of
> `backend/app/services/umlt/mdwfs.py`. Mistakes are ours.

### Literature

- Staub, P. (2009): *Über das Potenzial und die Grenzen der semantischen
  Interoperabilität von Geodaten – ein operationelles Verfahren zur Nutzung verteilter
  Systeme in Geodaten-Infrastrukturen.* Diss. ETH Nr. 18201, ETH Zürich.
  [PDF](https://ethz.ch/content/dam/ethz/special-interest/baug/igp/igp-dam/documents/PhD_Theses/102.pdf)
- Fichtinger, A. (2011): *Semantische Transformation im Kontext von INSPIRE – dargestellt
  am Beispiel der grenzüberschreitenden Bodenseeregion.* Dissertation, Technische
  Universität München.
- Kutzner, T. (2016): *Geospatial Data Modelling and Model-driven Transformation of
  Geospatial Data based on UML Profiles.* Dissertation, Technische Universität München.
- Donaubauer, A.; Straub, F.; Schilcher, M. (2007): *mdWFS: A Concept of Web-enabling
  Semantic Transformation.* 10th AGILE International Conference on Geographic Information
  Science, Aalborg.
- Donaubauer, A.; Kutzner, T.; Gnägi, H. R.; Henrich, S.; Fichtinger, A. (2010):
  *Webbasierte Modelltransformation in der Geoinformatik.* Modellierung 2010, Gesellschaft
  für Informatik, 269–284.
- Staub, P.; Gnägi, H. R.; Morf, A. (2008): *Semantic Interoperability through the
  Definition of Conceptual Model Transformations.* Transactions in GIS 12(2), 193–207.
- Carosio, A.; Schilcher, M.; Donaubauer, A.; Morf, A.; Staub, P.; Straub, F. (2006,
  2007): *Projekt mdWFS, Phase I und Phase II – Abschlussberichte.* BKG und swisstopo.
- Schilcher, M.; Donaubauer, A.; Carosio, A.; Fichtinger, A.; Henrich, S.; Staub, P.;
  Kutzner, T. (2008): *Projekt mdWFS, Phase III – Abschlussbericht.* Bundesamt für
  Kartographie und Geodäsie.
- Eisenhut, C. (2010): *INTERLIS 2 – GML 3.2 Mapping.* www.interlis.ch.

## The tools that run here

Every job is a call of a tool that others wrote and make freely available. The platform
shows the command behind it, so that it runs on one's own machine as well. Versions and
licences: [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

**ili2db (ili2pg, ili2gpkg), ilivalidator and ili2c** — *Claude Eisenhut, Eisenhut
Informatik AG.* The INTERLIS compiler, the import into and export from databases, and
the validator are the tools INTERLIS is worked with in Switzerland. Without them there
would be no import, no validation and no transformation here. Free software under the
LGPL. <https://github.com/claeis>

**GDAL/OGR** — *OSGeo and the GDAL contributors.* The format conversion of the page
*Conversion* is `ogr2ogr`, unchanged. <https://gdal.org>

**PostgreSQL and PostGIS.** The database in which every seat has its own schemas and to
which QGIS connects directly. <https://postgis.net>

**ili2py.** Reads the compiled model (IlisMeta16) and provides the basis for the class
diagram of the page *Model diagram*. <https://rudert-geoinformatik.github.io/ili2py>

**Ontop and Apache Jena Fuseki** — *Free University of Bozen-Bolzano · Apache Software
Foundation.* The knowledge graph of the page *Linked data* in two forms: virtual over
PostGIS (Ontop) and materialised in a triple store with GeoSPARQL (Fuseki).

**QGIS and Model Baker** — *the QGIS project · OPENGIS.ch and the Model Baker community.*
Not part of the platform, but part of the course: what `ili2pg` does here in the browser
happens in QGIS with Model Baker — the same import, on one's own machine.
<https://opengisch.github.io/QgisModelBaker>

**Web interface and server.** React, Mantine, MapLibre GL JS, Mermaid, TanStack Query,
Vite, Papa Parse, jsPDF and Tabler Icons; FastAPI, Pydantic, asyncpg, RDFLib and Shapely;
Traefik, nginx and Docker.

## Data and services

The exercises work with real, publicly available data and services. They belong to the
bodies named and are subject to their terms of use, not to the licence of this software.
File by file: [`interop-data`](https://github.com/jschito/interop-data#readme).

- **Federal Office of Culture (FOC / BAK)** — ISOS, the Federal Inventory of Swiss
  Heritage Sites of national importance, with its data model.
  <https://www.bak.admin.ch/isos>
- **Federal Office for Civil Protection (FOCP / BABS)** — the Swiss inventory of cultural
  property of national and regional significance (KGS) with its data model.
- **Federal Office of Topography swisstopo** — the map services of geo.admin.ch (WMS,
  WMTS), the water network of swissTLM3D, the model repository `models.geo.admin.ch` and
  the approximate formulas for converting Swiss national coordinates.
- **Cantons** — the cadastral surveying services on geodienste.ch (KGK) and the WMS and
  WFS services of the Canton of Zurich, for the exercises on OGC services.
- **City of Zurich** — the farm shop dataset (open data, CC0). Source: Stadt Zürich.
- **Federal Agency for Cartography and Geodesy (BKG), Germany** — elevation model (WCS)
  and the TopPlus map (WMS), for the exercises on OGC services.
- **OpenStreetMap** — the basemap: © OpenStreetMap contributors, Open Database License.
  For the WMS exercise also the OSM service of terrestris.
- **Wikidata** — the open knowledge graph of the SPARQL exercises (CC0).

## Teaching

**The course "Interoperability of GIS"** — *ETH Zurich, Institute of Cartography and
Geoinformation.* The platform was built for this course. Its exercise series, the example
models (Ilitown, Police Buildings, Zone Plan) and the questions behind them have grown
over many years — thanks to everyone who built them up and taught them.

**Claude Eisenhut** — *INTERLIS course.* The GINA example — two models and the data of a
zoning plan — comes from his INTERLIS course and is used in teaching with his permission.
The English versions in exercises F.3 and F.4 are derived from it.

**Students and colleagues.** Everyone who used the platform in class, reported errors,
asked questions and read critically made it better.
