# Third-party software

The MIT licence in [`LICENSE`](LICENSE) covers the code written for this project. The
platform is built from, downloads at build time, or talks to the components below. Each
remains under its own licence, which is authoritative — this list is a courtesy summary
and names the licence each project declares.

**Nothing listed here is copied into this repository.** The Docker builds download the
tools and libraries; an image built from this repository therefore contains software
under several licences, including copyleft ones (LGPL, GPL, AGPL). Whoever distributes such an
image, rather than building it themselves, has to meet those licences — in practice:
pass on the licence texts and say where the source of each component is. The links below
are those places.

Versions are the ones pinned in the Dockerfiles, `backend/requirements.txt`,
`mcp-geo-kurs/requirements.txt` and `frontend/package.json` at the time of writing; the
files are authoritative.

## Tools the worker runs

| Component | Version | Licence | Source | Used for |
| --- | --- | --- | --- | --- |
| GDAL/OGR (base image `ghcr.io/osgeo/gdal:ubuntu-small`) | 3.10.0 | MIT | <https://gdal.org> | `ogr2ogr` conversion |
| ili2pg (ili2db) | 5.3.1 | LGPL-2.1 | <https://github.com/claeis/ili2db> | INTERLIS → PostGIS, and back |
| ili2gpkg (ili2db) | 5.4.0 | LGPL-2.1 | <https://github.com/claeis/ili2db> | working store of the semantic transformation |
| ilivalidator | 1.15.0 | LGPL-2.1 | <https://github.com/claeis/ilivalidator> | validation |
| ili2c | 5.6.6 | LGPL-2.1 | <https://github.com/claeis/ili2c> | compiling models (IlisMeta16, XMI) |
| ili2py (binary, pinned by commit and checksum) | see `backend/Dockerfile.worker` | AGPL-3.0 | <https://rudert-geoinformatik.github.io/ili2py> | model diagram |
| OpenJDK 17 JRE (headless) | Ubuntu package | GPL-2.0 with Classpath Exception | <https://openjdk.org> | runs the Java tools |

The Java tools and `ili2py` are called as separate, unmodified programs; the platform does
not link against them. Whoever modifies `ili2py` and offers it over a network has to offer
its source to the users as well (AGPL-3.0, section 13).

## Services in the stack

| Component | Version | Licence | Source | Used for |
| --- | --- | --- | --- | --- |
| PostgreSQL | 16 | PostgreSQL Licence | <https://www.postgresql.org> | both databases |
| PostGIS (image `postgis/postgis`) | 3.4 | GPL-2.0-or-later | <https://postgis.net> | spatial types and functions |
| Ontop (image `ontop/ontop`) | 5.5.0 | Apache-2.0 | <https://ontop-vkg.org> | virtual knowledge graph |
| PostgreSQL JDBC driver | 42.7.15 | BSD-2-Clause | <https://jdbc.postgresql.org> | Ontop's database connection |
| Apache Jena Fuseki (GeoSPARQL) | 6.3.0 | Apache-2.0 | <https://jena.apache.org> | triple store |
| Eclipse Temurin JRE | 21 | GPL-2.0 with Classpath Exception | <https://adoptium.net> | runs Fuseki |
| nginx | 1.29 | BSD-2-Clause | <https://nginx.org> | serves the web interface |
| Traefik (on the host, not part of this stack) | — | MIT | <https://traefik.io> | reverse proxy, TLS — where the host already runs one |
| Caddy (image `caddy`) | 2.10 | Apache-2.0 | <https://caddyserver.com> | reverse proxy, TLS — in the local and the standalone stack |
| Python | 3.12 | PSF-2.0 | <https://www.python.org> | API, worker, MCP server |
| Node.js | 22 | MIT | <https://nodejs.org> | builds the web interface |
| Alpine Linux, Ubuntu (base images) | — | various, per package | — | base systems |

PostgreSQL and PostGIS run as a database server of their own; the platform talks to them
over the network protocol.

## Python libraries

| Package | Version | Licence |
| --- | --- | --- |
| fastapi | 0.170.8 | MIT |
| starlette | 1.11.2 | BSD-3-Clause |
| uvicorn | 0.35.0 | BSD-3-Clause |
| asyncpg | 0.30.0 | Apache-2.0 |
| pydantic | 2.11.7 | MIT |
| pydantic-settings | 2.10.1 | MIT |
| python-multipart | 0.0.37 | Apache-2.0 |
| argon2-cffi | 23.1.0 | MIT |
| cryptography | 51.0.1 | Apache-2.0 OR BSD-3-Clause |
| PyJWT | 2.15.1 | MIT |
| email-validator | 2.2.0 | Unlicense |
| httpx | 0.27.2 | BSD-3-Clause |
| rdflib | 7.0.0 | BSD-3-Clause |
| shapely | 2.0.6 | BSD-3-Clause |
| tzdata | 2026.4 | Apache-2.0 |
| mcp (Model Context Protocol SDK) | 2.3.0 | MIT |
| pytest (tests only) | 9.2.0 | MIT |

## JavaScript libraries and fonts

Shipped to the browser:

| Package | Version | Licence |
| --- | --- | --- |
| react, react-dom | 19.2 | MIT |
| react-router | 8.5 | MIT |
| @mantine/core, hooks, notifications | 9.5 | MIT |
| @tabler/icons-react | 3.46 | MIT |
| @tanstack/react-query | 5.101 | MIT |
| axios | 1.23 | MIT |
| maplibre-gl | 6.16 | BSD-3-Clause |
| mermaid | 12.3 | MIT |
| papaparse | 5.7 | MIT |
| jspdf | 4.2 | MIT |
| svg2pdf.js | 2.9 | MIT |
| Inter (`@fontsource/inter`) | 5.3 | OFL-1.1 |
| JetBrains Mono (`@fontsource/jetbrains-mono`) | 5.3 | OFL-1.1 |

Build and development only: Vite, `@vitejs/plugin-react`, ESLint with its plugins and
`typescript-eslint` (all MIT), TypeScript (Apache-2.0), type definitions from
DefinitelyTyped (MIT).

These tables name the direct dependencies. Their own dependencies are recorded in
`frontend/package-lock.json` and resolved by `pip` from the requirements files.

## Services the platform calls

Not software in the stack, but worth naming: OpenStreetMap tiles (© OpenStreetMap
contributors, ODbL), Wikidata (CC0), and the public OGC services of swisstopo,
geodienste.ch, the Canton of Zurich, BKG and terrestris. The hosts are listed in
`backend/app/services/ogc.py`; each service has its own terms of use.

## Data

Models and datasets are not software and are listed separately, file by file, in
[`interop-data`](https://github.com/jschito/interop-data#readme). The test fixtures in
`backend/tests/fixtures/umlt/` contain compiled forms (`.imd`, `.sql`) of some of these
models; the terms of the original model apply to them too.
