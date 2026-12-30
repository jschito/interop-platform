# Architecture and build specification

Web platform for the GIS-interoperability courses. Replaces the Windows `.bat` +
`psql` toolchain in [`scripts/`](../scripts/) with a Dockerised service.

> **Repository boundary:** this repository holds *application code only* — no IP
> addresses, no network topology, no credentials of any installation.
> `interop.example.org` and `APP_HOST` stand for the host name of yours.

---

## 1. Why this replaces the current setup

| Before | The platform |
| --- | --- |
| A database server reached through a port-forward into an internal network | An isolated stack with its own private Docker network; only the reverse proxy and, while a course runs, the database port face outward |
| Students install Java + ili2pg + correct JAR version themselves | Pinned tool versions inside the container — nothing to install |
| `.env` files with plaintext passwords mailed around | Login, per-seat credentials shown once in the browser |
| `generate_users.bat` / `reset_passwords.bat` / `delete_course.bat` run by hand on the lecturer's workstation | Admin UI + REST API, audit-logged |
| Course database on a server shared with other uses | Own PostgreSQL 16 + PostGIS container, roles that **expire on the course end date** |
| No ogr2ogr service | `ogr2ogr` conversion for every GDAL vector format |
| No visualisation | Web map + attribute browser over the student's own schema |

---

## 2. Components

```mermaid
flowchart LR
    browser["🌐 Browser"]
    gis["🗺️ QGIS · pgAdmin · psql"]

    subgraph host["Your computer or server (Docker)"]
        proxy["Reverse proxy<br/>Caddy or Traefik"]
        web["Web interface<br/>React"]
        api["API<br/>FastAPI"]
        worker["Worker<br/>ili2pg · ilivalidator · ogr2ogr"]
        db[("PostgreSQL + PostGIS<br/>workspaces and job queue")]
        subgraph extra["Optional"]
            kg["Knowledge graph<br/>Ontop · Fuseki"]
            mcp["MCP server"]
        end
    end

    browser -->|HTTP or HTTPS| proxy
    proxy --> web
    proxy -->|/api| api
    proxy -->|/mcp| mcp
    api -->|data, new jobs| db
    worker -->|fetches jobs, writes results| db
    gis -->|TLS, own database role| db
    api --> kg
    mcp --> kg
    mcp --> db
    kg --> db
```

| Service | Image | Public | Notes |
| --- | --- | --- | --- |
| `interop-web` | built from `frontend/` (nginx) | via Traefik | React 19 + Vite + Mantine |
| `interop-api` | built from `backend/` | via Traefik, `PathPrefix(/api)` | FastAPI + asyncpg |
| `interop-worker` | built from `backend/Dockerfile.worker` | **no** | same code, GDAL + Java runtime (ili2pg, ilivalidator); polls the job table |
| `interop-db` | `postgis/postgis:16-3.4` | **port published — deliberate**, see §6 | two databases, see §4 |
| `interop-kg` | built from `deploy/kg/` (Ontop) | **no** | virtual knowledge graph over schema `kg`, see §5.5 |
| `interop-triplestore` | built from `deploy/triplestore/` (Fuseki) | **no** | materialised copy of the graph, see §5.5 |
| `interop-mcp` | built from `mcp-geo-kurs/` | via Traefik, `PathPrefix(/mcp)`, token only | MCP server «geo-kurs» for the GeoAI course, see §5.6 |

Compose project name: `interop` (one project per installation, own private network, only
the reverse proxy's network shared, pinned images, resource limits). The proxy is
a Traefik the host already runs, or a bundled Caddy that an overlay adds, with the same
routing — on a server with HTTPS, on a single machine at
`http://localhost:8080` (`deploy/docker-compose.standalone.yml`, `docker-compose.local.yml`).

### 2.1 Two modes, one code base

`PLATFORM_MODE` decides whom an installation serves. `course` is what the rest of this
document describes. `local` is one person on their own computer.

The local mode is no second implementation. What an exercise needs, a database role with its
schemas, is a seat in a course; `services/workspace.py` creates one course with one seat at the
start (code `local`, reserved) and gives it to the first administrator. Pages, tools and jobs
are therefore the same. Only the administration goes: `/auth/me` issues the session by itself,
and the frontend hides sign-in, courses, account, cookie banner and legal texts (`useIsLocal`).

Leaving the sign-in away needs a fence of its own:

- the API refuses to start in this mode unless the web interface is bound to loopback;
- requests still need the session cookie, which is `SameSite=Lax`, so another website open in
  the same browser cannot act through it;
- only the host names `localhost` and `127.0.0.1` are answered (and `api`, for the MCP
  server), so a foreign name pointed at `127.0.0.1` (DNS rebinding) is refused;
- the default in the code is `course`. An existing installation does not lose its sign-in with
  an update; only `deploy/init_env.py` writes `local`.

## 3. Single host, single certificate

Both the SPA and the API live on **one host name**, the setting `APP_HOST`:

- `Host(APP_HOST) && PathPrefix(/api)` → `interop-api`
- `Host(APP_HOST) && PathPrefix(/mcp)` → `interop-mcp` (§5.6)
- `Host(APP_HOST)` → `interop-web`

One DNS record, one Let's Encrypt certificate, no CORS. The API is *also* CORS-configured
for `http://localhost:5173` so `npm run dev` works against a local backend.

## 4. Database layout

Two databases in one container — students get direct network access, so the application's
own data must be in a database their roles cannot even connect to.

**`interop_app`** — application state. `REVOKE CONNECT ... FROM PUBLIC`; only the API role
connects. Tables (`db/migrations/001_app_schema.sql`):

| Table | Purpose |
| --- | --- |
| `app_user` | login accounts (argon2 hash), role `admin` / `instructor` / `student` |
| `course` | course code, title, seat count, schema suffixes, start/end date, enrollment-key hash |
| `seat` | one per participant: DB role name, encrypted DB password, who claimed it |
| `job` | conversion / import jobs, claimed by the worker with `FOR UPDATE SKIP LOCKED` |
| `upload` | uploaded source files |
| `consent` | DSGVO/DSG consent log (categories, policy version, timestamp) |
| `audit_log` | every provisioning and destructive action |

**`interop_course`** — the teaching database. PostGIS + `uuid-ossp`. Per course a **group role** (`iat26`), per seat a
**login role** (`iat26_01`) with:

- `VALID UNTIL <course end + grace>` — credentials expire by themselves
- `CONNECTION LIMIT`, `statement_timeout`, `idle_in_transaction_session_timeout`
- one schema per suffix (`kgs_01`, `isos_01`, `result_01`), `AUTHORIZATION` the seat role.
  The names do not carry the course code, so courses that run at the same time need
  different suffixes: a course whose schema names exist already and belong to another
  role is refused (409) instead of being given schemas its seats cannot use
- `search_path` preset to the seat's own schemas — a direct port of
  [`scripts/generate_users.sql`](../scripts/generate_users.sql)

`REVOKE ALL ON DATABASE interop_course FROM PUBLIC`; `CONNECT` granted to course group roles only.

**Removing a course** drops what its roles own, as those roles: the API role created them
but deliberately does not inherit from them, so it is not the owner of a seat's schemas and
`DROP SCHEMA` is refused to it. It becomes the seat (`SET LOCAL ROLE`), runs
`DROP OWNED … CASCADE`, and drops the role; for the group role it first takes back the
grants it made on the database and on schema `public`. A schema is never dropped by its
name, so nothing of another course can go with it.

## 5. Jobs

Uploads and conversions are slow and must not block a request, so everything runs as a job:

1. `POST /api/v1/jobs/ogr2ogr` (or `/ili2pg/*`) validates input and inserts a `job` row.
2. `interop-worker` polls `SELECT ... FOR UPDATE SKIP LOCKED`, runs the tool as a
   subprocess with **argument lists — never a shell string**, streams stdout/stderr into
   `job.log`, and writes the result into the shared `interop_files` volume.
3. The SPA polls `GET /api/v1/jobs/{id}` and renders the log live.

Job kinds: `ogr2ogr`, `ili2pg_schemaimport`, `ili2pg_import`, `ili2pg_export`, `ilivalidator`,
`ili2py_diagram`, and for the semantic transformation (§5.4) `umlt_setup` and `umlt_transform`.
The ili2pg flag set is carried over verbatim from
[`scripts/import_data_to_schema.bat:139-145`](../scripts/import_data_to_schema.bat#L139-L145).

### 5.0 The command behind a job ("The same without the platform")

The conversion, INTERLIS and validation services are front ends over `ogr2ogr`, `ili2pg`
and `ilivalidator`. So that a participant can do after the course, on their own machine,
what the button did here, every such job can be shown as the command it stands for:

- `services/job_commands.py` holds `build_command`, moved out of the worker unchanged. The
  worker runs its result; `services/local_commands.py` calls **the same function** with
  stand-in values (the tool's plain name, the public database address, the participant's
  own file name, `<password>` where the password would be) — what is shown cannot drift
  from what is run, and the stored seat password is never read for it.
- The result is split into parts, each with an explanation key; the texts are in
  `frontend/src/i18n/local.de.ts` / `local.en.ts`. The hardening that only the platform
  needs (`--config …`, the `-if` allowlist) is returned separately: left out of the command
  to copy, but shown with the reason.
- `POST /api/v1/local-command` previews the command of a form (validated by the job's own
  request model; nothing runs, nothing is stored); `GET /api/v1/jobs/{id}/local-command`
  gives it for a job of the caller. `LocalCommandPreview` follows the form on the conversion
  page, `JobLocalCommand` sits under every job log of the five supported kinds.
- `tests/test_local_commands.py` fails when a flag in `services/tools.py` has no explanation,
  when a text is missing in either language, or when the versions shown differ from
  `backend/Dockerfile.worker`.

### 5.1 Validation (`ilivalidator`)

The one job kind that needs **no database and no seat**: it checks a transfer file
against its INTERLIS model, so a participant can validate before claiming anything.
It runs in the same worker (the image already carries a JRE), with its own pinned jar,
its own tighter timeout and a per-user hourly cap.

Two things make it more than a wrapper around a command line:

**An invalid file is a result, not a failure.** ilivalidator exits non-zero when the
*data* is invalid. That would mark the job `failed` under the normal rule, which is
wrong — the tool did its work. The outcome therefore lives in `validation_result.ok`,
and `job.status` keeps its narrower meaning: did the tool run at all. Only a run that
produces no verdict *and* a bad exit code is a failed job.

**Findings are grouped and explained.** [`services/validation.py`](../backend/app/services/validation.py)
parses the flat log into findings (severity, message, TID, class, line) and computes a
`group_key` per finding by blanking out everything value-like, so the same mistake on
200 objects collapses into one entry with a count. Each group carries an
instructor-curated hint from `validation_hint`, matched by regular expression against
the raw message — data in a table, editable during a course, not code.

Model resolution uses the same chain as ili2pg: course material first (so a model a
participant wrote themselves wins), then `models.interlis.ch`. Validation therefore
needs outbound access for models that are not in `shared_data/`.

**Sandboxing:** the worker runs as a non-root user, tools get the seat's own DB credentials
(so PostgreSQL permissions, not application logic, are the real boundary), per-job timeout,
upload size cap, and an allowlist of output formats.

## 5.2 CSV view (`/app/csv`) — no server involved

A table with per-column filters and sorting, plus a single-series chart of any two
columns, over an uploaded CSV. It is the counterpart to the INTERLIS pages: the same
kind of attribute data with no model, no types and no constraints, where the receiving
side has to *guess* what a column means. The inferred `123`/`abc` badge in each column
header is that guess, made visible.

Two properties are deliberate:

- **The file never leaves the browser.** Parsing (papaparse), filtering, aggregation and
  charting all run client-side. There is no upload, so no `upload` row, no retention
  window and no consent question — a CSV of real data can be inspected here without it
  becoming stored personal data.
- **The chart is hand-drawn SVG**, not a charting library — one series, one axis, no
  legend. It keeps the "the SPA fetches nothing from a third party" property of §7 and
  adds ~20 kB (papaparse) rather than a few hundred.

Rendering is capped (500 points for a line, 60 bars) and says so when it truncates;
past that a chart stops being readable, and the honest move is to narrow the filter or
aggregate by category rather than draw 3 000 marks.

## 5.3 OGC web services (`/app/ogc`) — two kinds of outbound request

The module for interoperability *through interfaces*: the page talks to real
public services (swisstopo WMS/WMTS, cantonal WFS, a German elevation WCS),
reads their `GetCapabilities`, puts layers on the map and shows, for every view,
the request the browser just made. It serves Exercise Series W.

The design rests on one distinction, and everything else follows from it:

- **Pictures** — WMS `GetMap`, WMTS tiles, legend graphics — are loaded by the
  browser itself as `<img>` requests, which `img-src https:` already allows.
- **Documents** — capabilities XML, `DescribeFeatureType`, WFS GeoJSON, WCS
  grids, `GetFeatureInfo` — have to be *read* by the page's code. CORS and
  `connect-src 'self'` both forbid that, so they are fetched server-side by
  [`routers/ogc.py`](../backend/app/routers/ogc.py) and handed back.

That proxy is the one place where a URL from the client becomes an outbound
request, so it is fenced in [`services/ogc.py`](../backend/app/services/ogc.py):
an **exact-match host allowlist** (no suffix matching, no IP literals, no ports,
no credentials, https only), redirects followed by hand with every hop
re-validated, the body size-capped while streaming, and the answer returned
**inside a JSON envelope** — never passed through, so a foreign document is never
served as a page on our own origin. `OGC_EXTRA_HOSTS` adds hosts without a
release. A shared TTL cache sits in front, because a class of 25 opening the same
2.7 MB capabilities document within a minute is 25 identical requests to
swisstopo.

An upstream error is a **result, not a failure**: a `ServiceException` arrives
with its status and body intact, because reading it is half of what the page
teaches (the WMS answers `HTTP 200` with `text/xml` — the lesson is that a client
must check the content type, not assume an image).

### The tile-loading trap

MapLibre fetches raster tiles with `fetch()` by default, in order to read their
cache headers — which `connect-src 'self'` blocks. Tiles therefore load only when
the map is created with **`refreshExpiredTiles: false`**, which makes MapLibre use
an `HTMLImageElement` instead. This applies to every map in the SPA, so the
OpenStreetMap basemap added in the previous session was subject to it too; all
three maps now set it. It is invisible in development, where Vite sends no CSP.

### The worker trap (maplibre-gl 6)

From 6.x MapLibre is ESM and finds its web worker through `import.meta.url` with a
computed file name, which Vite cannot follow: after a build the worker would be missing
and every map empty. `lib/maplibre.ts` imports the worker with `?url` (an asset of our
own under `/assets/`, allowed by `script-src 'self'`) and calls `setWorkerUrl`; all map
components import MapLibre from there. nginx's `mime.types` maps only `.js`, and a module
worker served as `application/octet-stream` is refused, so `/assets/*.mjs` is sent as
`text/javascript` (`frontend/nginx.conf`).

Coordinate handling is deliberately dependency-free
([`lib/crs.ts`](../frontend/src/lib/crs.ts)): Web Mercator, WGS 84, LV95/LV03 via
swisstopo's approximate formulas and UTM via Snyder's series cover every service
in the exercise, so no proj4 build has to be shipped. Axis order lives there as
well, since it is the single most common reason an OGC request comes back empty —
and the page demonstrates it rather than hiding it.

## 5.4 Semantic transformation (`/app/transformation`) — UMLT and mdWFS

Element E of the MDDTWR. Two INTERLIS models and a dataset written against the first
go in; the user describes, at the level of the models, how the first becomes the
second; a dataset that validates against the second comes out. The description is a
**UMLT** transformation model, the interface around it is the **model-driven WFS**
(mdWFS) of the ETH Zurich / TU Munich project of 2006–2011.

No implementation of either was ever published, so this one is built from the
specification: the UMLT HUTN grammar (Staub 2009, ch. 5.3.3; Fichtinger 2011, app. C),
the metamodel (Staub, fig. 5.7), the function catalogue (Fichtinger, table 12), the
rules for identifiers and associations (Staub, ch. 5.4.3) and `mdwfs.xsd` (Staub,
app. D). The transformation model printed in Staub's appendix F parses unchanged —
that is a test (`tests/fixtures/umlt/staub_2009_appendix_f.ilit`).

### The chain

Every step is a tool run with its command line in the job log. Only the middle one is
this application's own code.

| Step | Tool | From → to |
| --- | --- | --- |
| compiler | `ili2c -oIMD16`, `-oUML` | model → compiled model (IlisMeta16), model as XMI |
| one-to-one processor, in | `ili2gpkg --schemaimport`, `--import` | XTF/ITF → source store |
| check | `ilivalidator` | source data against the source model |
| **semantic transformation** | `services/umlt` | source store → target store |
| one-to-one processor, out | `ili2gpkg --export` (`--ILIGML20`) | target store → XTF/ITF, INTERLIS-GML |
| check | `ilivalidator` | target data against the target model |

**The engine never reads or writes a transfer file.** On both sides stands ili2db,
which derives a table layout from the compiled model. That is the architecture of the
2009 prototype (ili2ora and an Oracle schema) with a file in place of the server, and
it is why INTERLIS 1, 2.3 and 2.4 and INTERLIS-GML all work without a line of parsing
code here. How a class or attribute is called in SQL is looked up in the `T_ILI2DB_*`
tables ili2db writes — never guessed.

**ili2gpkg, not ili2pg.** Same ili2db, a GeoPackage behind it: a transformation needs
no seat, no schema, and nothing is shared between two participants' jobs. The store is
created with `--sqlEnableNull` (an incomplete mapping must produce a result the
validator can judge, not an `INSERT` that fails) and without `--createGeomIdx` (its
triggers call SpatiaLite functions; the engine writes with plain SQLite).

**The engine does not judge.** A missing mandatory value or an enumeration value the
target does not know is written (or left empty) and reported; the verdict is
ilivalidator's. The mapping is a hypothesis, the model is the judge — the same
separation as in §5.1, where an invalid file is a result and not a failed job.

### What a TRAFO_ACTION means here

The grammar leaves this to the implementation, so it is stated in `engine.py` and
repeated here because every exercise depends on it:

- The **first input pin drives** the action: one run per object (after the pin's `WHERE`).
- Every further input pin is **reached from an earlier one** — through a
  `VIRTUAL ASSOCIATION` or an association of the source model. A run without a partner is
  kept with that pin undefined (leftjoin) unless the virtual role says `{1}` (equijoin).
- A pin connected to nothing is available **as a whole only** — to `Topo.areabuilder`,
  which builds surfaces from all its boundary lines.
- Each run creates one object per output pin; a rule that yields several values
  (`String.split`) creates one per value (1:n).
- Identifiers are carried over from the driving object. A target association is realised
  from an explicit rule, between objects created in the same run, or — when exactly one
  association of the source model corresponds — from that one.

**Read on the source side (since 2026-11-21, for ISOS_V2):**

- **Class hierarchies.** A class carries its inherited attributes and roles. ili2db
  (default smart1) stores a subclass in its base class's table, told apart by `T_Type`;
  a pin on a class reads its objects *and* those of its subclasses (a pin on
  `ISOS_V2.ISOSBase.Ortsbild` sees the extended `ISOS_V2.ISOS.Ortsbild`), and one row is
  one object whichever pin reads it.
- **Structures and BAGs.** Read from their tables in transfer order. A path through a
  BAG reads its **first element** (warning `bag-first`); `String.join(pin->bag->attr,
  sep)` lists all of them; an input pin of the STRUCTURE reached from the owner's pin
  runs **once per element**. IlisMeta16 writes every structure-typed attribute as a
  MultiValue: max 1 is a single structure, otherwise a BAG/LIST.
- **Multilingual texts** (`LocalisationCH_V1.MultilingualText`) are read as text — the
  column ili2db expands for the text without a language.
- The source store is created with `--createBasketCol`: a model whose topics extend
  other topics cannot be imported without it. Target stores stay without, since this
  service writes them itself and an object without a basket would not be exported.

Not supported, and said so by the checker before anything runs: writing into a class
hierarchy (an output pin on a class that extends or is extended), assigning attributes of
structures (`a->b->c := …`), more than one `TRANSFORMATION` per mapping model. Arcs are
stroked to line segments.

### Three representations, one tree

A mapping exists as a diagram, as text (HUTN, `*.ilit`) and as XMI. `syntax.py` holds
the tree; the editor's diagram is a view of it, the text is printed from it, `xmi.py`
serialises it. **The browser never writes UMLT**: it changes the tree and
`POST /transform/check` prints the text, so the three cannot drift apart. The XMI uses
the metamodel's vocabulary but is not byte-compatible with the prototype's files —
that serialisation came out of an Ecore model that was never published.

`check.py` resolves a mapping against the two models without touching data and returns
diagnostics plus the **coverage**: which mandatory target attributes no rule fills, and
which source attributes no rule reads. Those two lists are "a semantic transformation is
in general neither complete nor reversible" made concrete, and the page shows them.

### The service

`/api/v1/mdwfs/{setup}` speaks the protocol — KVP and XML, `mdwfs.xsd` element names,
version 0.1:

| Request | Answer |
| --- | --- |
| `SERVICE=MDWFS&REQUEST=GetCapabilities` | the conceptual schemas: the source, and one `TargetSchema` per transformation carried out |
| `…&REQUEST=DescribeFeatureType&TYPENAME=<model>&OUTPUTFORMAT=XMI` | the model as XMI (ili2c) |
| `POST` an `mdwfs:DoTransform` document | `mdwfs:DoTransformResponse` with the address of the new WFS; the job id is its `handle` |
| `…/source/wfs`, `…/results/{job}/wfs` | an ordinary WFS 2.0 (GetCapabilities, DescribeFeatureType, GetFeature in GML 3.2 or GeoJSON) |

An "mdWFS instance" is a **set-up** (`umlt_setup` job): one source dataset with its
model, plus the target model. The prototype had one fixed data source per server; here
every participant brings their own. Two further departures, both documented in
`mdwfs.py`: `TargetSchema` may *reference* the target model instead of embedding it as
XMI, and DoTransform answers at once while the transformation runs as a job.

**All of it requires a login.** The result WFS is "ordinary" in protocol, not in
reach: there is no unauthenticated endpoint, so QGIS cannot be pointed at it. That was
a decision (2026-11-19), not an omission — a public, token-protected URL per result is
the natural next step and a new attack surface that should be chosen deliberately.

### Security notes

- A set-up and a result are a job row plus its output directory. Every route resolves the
  job by id **and** owner (staff may read) and answers 404 otherwise; the directory path
  is built from the id the database returned, never from the request.
- Downloads are looked up in an allowlist of names (`umlt_jobs.RESULT_DOWNLOADS`).
- The engine runs as a **subprocess** like every other tool: killable on timeout,
  without the application's secrets, capped at 250 000 objects and 3 million join pairs.
- XML from outside (XMI, DoTransform) is refused if it carries a DOCTYPE or an entity
  declaration, and capped at 2 MB.
- Solutions of exercises (`shared_data/umlt/solutions/`) are served by one route that
  checks the role; they are `.ilit` files, which `/materials` does not list. **They are in
  the repository** — if it is ever made public, they leave it first.

### Fixtures are captured, not written

`backend/tests/fixtures/umlt/` holds what ili2c and ili2gpkg actually produced (compiled
models, working stores as SQL text). `scripts/make_umlt_test_fixtures.py` regenerates
them; run it after bumping `ILI2C_VERSION` or `ILI2GPKG_VERSION` and read the diff.

## 5.5 Knowledge graph (`/app/linked-data`, tabs "Wissensgraph" and "Triplestore")

The federal inventories of cultural property (KGS, model `KGS_PBC_V2_2`) and of heritage
sites (ISOS, model `ISOS_V2`), as SPARQL/GeoSPARQL — served **twice**, so the course can
compare a virtual graph with a triple store on the same questions:

| Service | Image | What it is | Reached by |
| --- | --- | --- | --- |
| `kg` | `deploy/kg/Dockerfile` (Ontop 5.5.0 + PostgreSQL JDBC 42.7.15) | **virtual** graph: rewrites SPARQL into SQL on schema `kg` of `interop_course`; GeoSPARQL filters become PostGIS functions on GiST-indexed columns | API only, `POST /api/v1/sparql/kg` |
| `triplestore` | `deploy/triplestore/Dockerfile` (Jena Fuseki GeoSPARQL 6.3.0, Temurin 21) | **materialised** graph: the triples Ontop wrote out, in memory, RDFS inference, read-only | API only, `POST /api/v1/sparql/triplestore` |

Both are on the private network only — no Traefik labels, no published port, no
authentication of their own. The API is their one client and the fence
(`routers/sparql.py`, `guard_graph_query`): login, SELECT and ASK only (rdflib parses the
text, so updates never pass and CONSTRUCT/DESCRIBE cannot stream the graph), no `SERVICE`,
45 s timeout, 5 MB and 2000-row caps, 300 queries per user and hour. Standard prefixes
(`kg:`, `res:`, `voc:`, `geo:`, `geof:`, `uom:`, `skos:` …) are added when a query leaves
them out.

```text
KGS and ISOS (downloaded)       ──ili2pg──► interop_course.kg_kgs / kg_isos   (as in the exercises)
                                   kg-schema.sql ──► interop_course.kg  (WGS 84, GiST)  ◄── kg (Ontop) ◄─┐
                          ontop materialize ──► ${DATA_ROOT}/kg/kg-materialized.ttl ──► triplestore ◄────┤
                                                                                          API guard ─────┘
```

**Files** (`deploy/kg/`): `ontology.ttl` (our teaching ontology: `kg:CulturalProperty` with
the subclasses A / A with enhanced protection / B, `kg:SettlementSite` and
`kg:ExtendedSettlementSite`, all subclasses of `geo:Feature`), `facts.ttl` (KGS categories as
SKOS, the concept schemes, the 26 cantons as the IRIs of **ld.admin.ch**), `mapping.obda`
(columns → triples), `kg-schema.sql` (schema `kg` and role `kg_reader`), `ontop.properties`
(no secrets), `load-reference.sh` (builds it all).

**Role `kg_reader`:** login, `CONNECT` on `interop_course`, `USAGE` and `SELECT` on schema `kg`
only, `default_transaction_read_only`, `statement_timeout` 30 s, connection limit 10. Its
password is `KG_DB_PASSWORD` in `deploy/.env` (letters and digits only); the script passes it
through stdin, never on a command line.

**Building and refreshing:** with the stack up, on the host, from the repository root:

```bash
bash deploy/kg/load-reference.sh                 # import + schema + graph
bash deploy/kg/load-reference.sh --skip-import   # schema + graph only
```

The import takes about three minutes (ISOS is 48 MB); it drops and rebuilds `kg_kgs`,
`kg_isos` and `kg`, never anything else. Ontop starts lazily, so it runs before the first
build and answers once schema `kg` exists; Fuseki starts with the ontology alone until the
materialised file is there.

**Verified 2026-11-27** (local stack): every example on the page gives the same rows on both
services; the spatial join "KGS objects in ISOS perimeters" matches the SQL of the course
exercise on the original LV95 data (Genève 90, Chur 29, Gruyères 10). Ontop answers it in
about 0.1 s through the index, Fuseki in about 5 s — the difference the tab is for.
Distances differ in the millimetre range (two geodesic libraries).

**Traps found while building it:**
- Ontop does not recognise a PostGIS `geometry` column as `geo:wktLiteral`; mapped directly
  it emits EWKB hex. The mapping reads `ST_AsText(geom, 7)` — Ontop still turns
  `geof:sfWithin` back into `ST_Within` on the indexed column.
- OWL API reads `rdfs:range geo:wktLiteral` as a class unless `geo:wktLiteral a rdfs:Datatype`
  is stated, and then calls `geo:asWKT` an object property; Ontop refuses the mapping.
- Ontop's SQL parser fails on `WHERE extended` (keyword) and on a bare boolean column; the
  column is `is_extended` and the source compares `= TRUE`.
- `ontop materialize` logs to stdout and appends `.ttl` to the `-o` name; `ADD` from a URL
  leaves files at 0600 (hence `--chmod=0644` for the driver).
- GeoSPARQL Fuseki: `--update` is a switch (no value), `--loopback` takes one.
- The KGS file holds the **national** inventory only: all 3434 objects are category A; the B
  objects are kept by the cantons.

## 5.6 MCP server «geo-kurs» (`/mcp`, page "MCP-Zugang")

Course "GeoAI in der Praxis", modules 5 and 6: a language model gets tools over the course
data and has to show, call by call, where every number in its answer comes from. The
server speaks MCP (SDK `mcp` 2.3.0, Streamable HTTP, stateless, JSON responses) at
`https://<APP_HOST>/mcp`, so Open WebUI, Claude, IDEs and the participants'
own Python clients all connect the same way.

| Tool | Does | Limits |
| --- | --- | --- |
| `kulturgueter_suchen` | fixed SPARQL pattern on Ontop: KGS objects by municipality, canton, term, LV95 box | 200 objects, values escaped into the literal |
| `wissensgraph_abfragen` | own SPARQL on Ontop or Fuseki | the §5.5 guard (`backend/app/sparql_guard.py`, the same file), 200 rows |
| `postgis_lesen` | one SELECT/WITH on `kg`, `kg_kgs`, `kg_isos` | role `mcp_reader`, read-only transaction, 15 s, 200 rows |
| `geo_operation` | buffer, intersection, difference, union, within_distance, distance, area, length, centroid | GEOS (shapely) in LV95; refuses degrees; 30 s |
| `gewaesser_im_ausschnitt` | swissTLM3D water network from api3.geo.admin.ch | box ≤ 5 × 5 km in LV95; model solution of the tool participants write in module 6 |
| `quelle_anzeigen`, `quellen_auflisten` | show stored results | 200 objects |

**Sources instead of coordinates in the conversation.** A model cannot carry a few hundred
river segments from one call into the next. Every tool that produces geometries keeps them
in memory under a short name (`gewaesser_1`, `kulturgueter_2`, `ergebnis_3`) and answers
with a summary; `geo_operation` takes names (or a WKT in LV95). Per participant at most 12
sources, 5000 features and 400 000 vertices each, three hours — one process, so the store
and the rate limit need no Redis (`mcp-geo-kurs/geo_kurs/sources.py`).

**Access: personal tokens, checked by the API.** Language-model clients send a bearer token
with every request; they cannot do a password login with a cookie. Participants create
tokens on the page "MCP-Zugang" (`/app/mcp`): `gk_` + 32 random bytes, shown once, stored
as SHA-256 in `interop_app.api_token` (migration 008), at most 5 valid per person, at most
90 days, revocable, good for MCP only — never for the API. The MCP container has **no**
access to `interop_app`: it asks the API (`POST /api/v1/mcp/introspect`) and presents
`MCP_SERVICE_KEY`, a secret only the two containers share. Without that key the endpoint
answers 403, so it is closed although it sits under the public `/api` prefix. That key is
the "service access" the MCP server needed; a per-participant token keeps every call
attributable and lets a person cut their own access. Answers are cached for 60 s (a revoked
token stops within a minute). 600 requests per participant and hour.

Why not a service account calling the API with one shared token: the API's routes check a
*person* (`current_user`), the rate limits are per person, and the course needs per-person
logs; one shared identity would have needed a second set of rules.

**What it can touch.** Its own image (`mcp-geo-kurs/Dockerfile`, uid 10003, read-only root,
`cap_drop: ALL`, 512 MB), only the variables in compose (no `env_file`, so none of the API's
secrets), role `mcp_reader` (`deploy/mcp/mcp-role.sql`: `CONNECT` on `interop_course`,
`SELECT` on three reference schemas, no participant schema; `deploy/mcp/setup-role.sh`
creates it, `load-reference.sh` re-grants after rebuilding the schemas), the two SPARQL
services on the private network, and one outbound host, `api3.geo.admin.ch`. Logs: one
JSON line per tool call with the account id (never a name or address), arguments, rows,
duration; no access log.

**Secrets:** `MCP_DB_PASSWORD` (letters and digits), `MCP_SERVICE_KEY` (≥ 32 characters,
letters and digits) in `deploy/.env`. Setup after the first start:
`bash deploy/mcp/setup-role.sh`, from the repository root.

**Not here:** access to a language model. Participants bring a client, or the course runs
an instance.

**Verified 2026-11-28 on the live stack**, with the official SDK client against
the course instance and a token of the check account (26 of 26): 401 without
or with an unknown token; seven tools listed; the seven Linked Data examples give the same
row counts on both endpoints (Ontop 0.02–0.2 s, Fuseki up to 1 s for the spatial join);
`kulturgueter_suchen` Uster = 5 objects = `kg_kgs.kgs_objekt` in SQL; the LV95 box around
Uster gives the same 5 objects as `ST_Within` in LV95; 393 water features of swissTLM3D in
0.4 s; `within_distance` 100 m = `buffer` + `intersection` (one object: KGS 9709, the
pile-dwelling site in Lake Greifensee); refusals for degrees, a 50 km box, `DELETE` and
`SERVICE`. Through the API (session of the check account): create 201, 365 days 422,
introspection 200 with the key / 403 without / 401 after revoke, `/sparql/kg` and
`/sparql/triplestore` 200 (3434 objects each), `/me/export` lists the tokens without hashes.
`mcp_reader` reaches `kg`, `kg_kgs`, `kg_isos` (and PostGIS's `topology`), no participant
schema, no `interop_app`. **Not checked:** the page "MCP-Zugang" in a browser (no login
with a real account), a real chat client with a language model, the 60-second revocation
delay timed against the live endpoint.

**Trap:** `ST_Transform(geom, $2)` with an untyped parameter fails — PostgreSQL picks the
overload that takes a PROJ string and types `$2` as text. Cast `$2::integer`.

## 6. Exposing PostgreSQL — deliberate exception to a hardening rule

The usual rule is *never publish database ports*. Here it is published on purpose:
connecting **QGIS to a real PostGIS server is the course content**. Compensating controls:

1. Own container on its own private network — never a database shared with another
   application on the same host.
2. `pg_hba.conf` accepts **`hostssl` only**, `scram-sha-256`; non-TLS is rejected.
3. Seat roles are `NOSUPERUSER NOCREATEDB NOCREATEROLE`, `VALID UNTIL` the course end.
4. The superuser is **not** reachable from outside (`hostssl … reject` for `postgres`).
5. Per-role connection limits and statement timeouts.
6. The port is reachable **only while a course runs**. A `db-gate` service opens it from a
   course's first day through the last day of its grace period and drops new connections
   from outside on every other day — the same days on which the seat credentials are valid,
   so the network and the database agree. See [DNS_AND_EXPOSURE.md §3](DNS_AND_EXPOSURE.md).
7. `HOST_BIND` defaults to `127.0.0.1`, so a deploy that forgets to think about exposure
   binds to loopback rather than to the world. Production sets `0.0.0.0` once; from then on
   the gate is the switch, driven by the course dates.

## 7. DSGVO / DSG

- Cookie banner with **granular categories**; only strictly-necessary (session) cookies are
  set before consent. No analytics/CDN/font fetches from third parties — the SPA ships its
  own fonts, so "reject all" is a fully functional site.
- Consent is stored server-side in `consent` with the policy version, so you can prove what
  was agreed to and when. Withdrawal is one click and re-opens the banner.
- Data-subject rights: `GET /api/v1/me/export` (JSON of everything stored about the user)
  and `DELETE /api/v1/me` (account + uploads + jobs; DB role dropped).
- Retention: uploads and job outputs are deleted `FILE_RETENTION_DAYS` after the job ends;
  courses can be purged wholesale (successor of `delete_course.bat`).
- No IP addresses stored in clear — `consent.ip_hash` is a salted hash.

### 7.1 Terms of use

The terms of use (`/nutzungsbedingungen`, text in `frontend/src/i18n/terms.de.ts` and
`terms.en.ts`; German prevails) are what the course T&Cs of the operator point to for the
platform. They bind only who accepted them, so acceptance is enforced and recorded:

- **Registration** needs `accept_terms: true` (a box that is not pre-ticked); the account
  row stores `terms_version` and `terms_accepted_at` (migration 009).
- **Accounts older than the terms, and everyone after a new version**: `UserOut.terms_accepted`
  is false, the SPA shows `TermsGate` instead of the application, and `POST /api/v1/auth/terms`
  records the acceptance. `POST /seats/claim` answers 403 until then, so scripted access
  gets no database login without it either.
- **A new version** is a change of `TERMS_VERSION` (backend settings, `deploy/.env`). Bump it
  together with the date in both text files. Every acceptance also writes a
  `user.terms_accept` (or `user.register`) audit entry with the version, so earlier
  acceptances stay traceable.
- The gate is in the SPA; apart from the seat claim, the API does not refuse an account that
  has a seat from before the terms and never opens the SPA again.

### 7.2 The operator is configuration

The imprint, the privacy policy and the terms of use speak for whoever runs an instance.
The software is published, so a copy must never speak for its authors: nobody is named in
the code. The operator comes from the settings `OPERATOR_NAME`, `OPERATOR_LEGAL_FORM`
(`_EN`), `OPERATOR_OWNER`, `OPERATOR_REGISTER_NO`, `OPERATOR_PLACE` (`_EN`) and
`OPERATOR_EMAIL`; name, place and e-mail are the minimum.

- `GET /api/v1/legal/operator` (public) hands them to the SPA. The texts carry `{host}`,
  `{operator}` and `{seat}` where the instance and its operator belong; the host is the one
  the page was opened on.
- **Without an operator** the three pages show a notice instead of a text, there are no
  terms to accept (`terms_accepted` is true for everyone, registration asks for no tick),
  and outgoing requests to Wikidata, the OGC servers and geo.admin.ch carry a User-Agent
  that says "operator not configured" instead of a contact address.
- **Outside development that state cannot be reached**: `validate_security` refuses to
  start the API and the worker, because an instance other people use needs an imprint.
- Whoever sets the values adopts the shipped texts as their own. They state hosting in
  Switzerland, the retention periods, Swiss law and the operator's seat as place of
  jurisdiction — to be changed where they are not true.
- `backend/tests/test_operator_config.py` fails if the operator of the original instance
  is written into the code again. The footer's copyright line names the copyright holder
  of the software, which is a different thing and stays.

## 8. Migration path from the current scripts

| Legacy | Replacement |
| --- | --- |
| `generate_users.bat` + `.sql` | `POST /api/v1/admin/courses` → provisioning service |
| `setup_database.bat` | container init (`db/init/`) + per-course grants |
| `reset_passwords.bat` | `POST /api/v1/admin/courses/{code}/seats/{n}/reset` |
| `generate_env_files.py` | seat page in the SPA + CSV/`.env` download |
| `import_data_to_schema.bat` | `ili2pg_*` jobs |
| `delete_course.bat` | `DELETE /api/v1/admin/courses/{code}` |
| `create_user_package.bat` | per-seat download bundle |

`shared_data/` (models, exercise data, mappings) is mounted read-only into the API and the
worker as the course-material library. The federal inventories KGS and ISOS are not in it:
staff download them with one click (`routers/federal_data.py`, job kind `federal_data`,
`services/federal_data.py`) into `DATA_DIR/material`. `services/course_material.py` looks a
key up in both folders. Downloaded files have fixed names without a date, so mappings and
examples can refer to them; `source.json` beside them records release, checksum and original
names. The server fetches from two fixed addresses at `data.geo.admin.ch` only, compares the
SHA-256 the service publishes, refuses a file written in another model, and replaces the
folder in one step — a failed download leaves the installed release untouched.

## 9. Status

**Verified end to end** on a local stack (2026-08-03), from an empty volume:

- container init creates both databases, TLS and `pg_hba`; migrations apply on API start
- admin login → create course (3 seats) → roles with `VALID UNTIL`, schemas owned by their
  seat, `search_path` and timeouts preset → credentials CSV
- student registration with enrollment key → seat claim
- `ili2pg --schemaimport` of `KGS_PBC_V2_2` (32 tables), then catalogue (163 objects) and the
  full KGS inventory, all as the seat's own role
- `/data/layers` (33 layers), GeoJSON reprojected to WGS 84, attribute rows, read-only SQL
  console rejecting `CREATE TABLE`
- isolation: plaintext connections refused, superuser refused over the network, seat 01
  cannot touch `kgs_02`, no seat can connect to `interop_app`

Not yet done: ogr2ogr path exercised only through unit-level command construction (no upload
round trip yet), MVT tiles (GeoJSON only), per-seat download bundle, SMTP for password reset,
a backup and restore guide.

**Validation module (§5.1), added 2026-08-04.**

Verified against the real tool:

- worker image builds; `ilivalidator-1.15.0` unpacks and passes the build-time smoke test
- the shipped KGS delivery (17 675 objects, 7.5 MB) validates clean in 9 s, exit 0,
  `...validation done` — parsed as `ok=true`, 0 errors
- `shared_data/exercise_data/KGS_with_errors.xtf` — a hand-written exercise file with six
  planted model violations — produces exactly those six errors, exit 1,
  `...validation failed`, parsed as `ok=false` with the job still `succeeded`
- every message from both runs matches a curated hint; the two identical errors group
  into one entry with count 2, while two different missing attributes stay apart
- 30 parser tests, including one fixture captured verbatim from the run above and one
  excerpt from the log the Bundesamt shipped with the KGS delivery

The real run corrected two guesses, which is why it was worth doing before deploying:
1.15.0 writes `line 44:` with **no filename**, so the first parser silently dropped every
line number; and the version banner carries a build hash that had to be trimmed. Both are
now regression-tested.

**Verified in a browser, 2026-08-05.** The end-to-end path upload → job → report, the
per-user rate limit (429) and the instructor overview (403 for students) were all driven
through a logged-in Chromium session against a running stack.

That pass found the module had been reporting **1 of 6 errors**: the worker invoked
ilivalidator with `--log` and then parsed *stdout*, which the tool truncates to the first
finding once a log file is set. The parser was correct throughout — its fixture is the log
file — so 30 green tests coexisted with a broken feature. The report is now built from the
log file, with stdout as the fallback for a run that died before writing one.

The same pass found that an `ESRI Shapefile` conversion, which writes a directory rather
than a file, was handed to `FileResponse` unchanged: the job reported SUCCEEDED and the
download delivered the JSON error body as the result file. Directory outputs are now zipped.

## 10. Deployment: the data directory belongs to uid 10001

The API and the worker run as **uid 10001**. `${DATA_ROOT}/files` is a bind mount, so the
container inherits the *host's* ownership and nothing in the image can correct it.

If that directory belongs to anyone else, every write fails at runtime and the platform
looks broken in four different ways at once: uploads answer `500`, ogr2ogr and ili2pg jobs
end as `Internal worker error`, and validation cannot start. Nothing fails at deploy time,
so it stays invisible until somebody actually uses the platform. This happened on
2026-08-04, caused by an earlier instruction here to `chown` the data directory to the
login user.

The stack now does this itself: the one-shot service `init-data` creates `uploads/` and
`outputs/` and hands them to 10001 before the API and the worker start, from a root
container so no installation needs `sudo` for it (`deploy/deploy-remote.ps1` does the same
before it uploads). To check by hand:

```bash
ls -lan /data/interop/files          # both directories must show 10001
docker exec interop-api-1 sh -c 'touch /data/uploads/.probe && rm /data/uploads/.probe'
```

The PostgreSQL volume follows the same rule with a different number — it belongs to uid
`999`, the `postgres` user inside its own image.
