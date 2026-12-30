# Technical overview

How the platform is built and protected, and what an operator should know. The
[README](../README.md) says what it is for and how to start it; the reasons behind the design
are in [ARCHITECTURE.md](ARCHITECTURE.md).

---

## The command behind every job

A learning platform that only offers buttons teaches buttons. So under the log of every
conversion, import, export and validation — and live on the conversion page, while the
options are being chosen — stands the command for one's own machine:

```bash
ogr2ogr -f GPKG gemeinden.gpkg gemeinden.shp -s_srs EPSG:21781 -t_srs EPSG:2056 -skipfailures

java -Xmx1024m -jar ilivalidator-1.15.0.jar \
  --modeldir "<model-folder>;http://models.interlis.ch/" --log validation.log kgs.xtf
```

- for **PowerShell or bash**, ready to copy;
- with **placeholders** where a password, a model folder or a file belongs — the seat
  password never leaves the server;
- with **every flag explained**, and the flags that exist only to harden the server set
  apart, so nobody copies them without knowing why;
- with the **tool version** the platform runs and where to download it.

The command is built by the same code that builds the worker's own
([`backend/app/services/job_commands.py`](../backend/app/services/job_commands.py)), so the
two cannot drift apart. Details: [`docs/ARCHITECTURE.md §5.0`](ARCHITECTURE.md).

---

## How it works

### Architecture

Everything runs as one Docker Compose stack behind a reverse proxy — a Traefik the host
already runs, or the Caddy the stack brings along.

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

| Service | Image / build | Public | Role |
| --- | --- | --- | --- |
| `interop-web` | `frontend/` (nginx) | via Traefik | React 19 + Vite + Mantine SPA |
| `interop-api` | `backend/Dockerfile` | via Traefik, `PathPrefix(/api)` | FastAPI + asyncpg; auth, courses, jobs, data |
| `interop-worker` | `backend/Dockerfile.worker` | **no** | same code on a GDAL + JRE base; runs the tools |
| `interop-db` | `postgis/postgis:16-3.4` | port published **only during a course** | two databases (see below) |

The knowledge graph (Ontop, Jena Fuseki) and the MCP server are further private services;
see [`docs/ARCHITECTURE.md §5.5–5.6`](ARCHITECTURE.md).

The SPA and the API share **one hostname and one TLS certificate**: the proxy routes
`/api` to the API, `/mcp` to the MCP server and everything else to the SPA. One
origin means no CORS in production. The API is *also* CORS-configured for
`http://localhost:5173` so `npm run dev` works against a local backend.

### The two databases

Two databases live in the one PostgreSQL container, because participants get direct
network access and the application's own data must sit where their roles cannot reach
it.

- **`interop_app`** — application state: accounts (argon2 password hashes), courses,
  seats (encrypted DB passwords), jobs, uploads, consent log, audit log. `CONNECT` is
  revoked from `PUBLIC`; only the API role connects here.
- **`interop_course`** — the teaching database. Per course a **group role** (e.g.
  `iat26`); per seat a **login role** (e.g. `iat26_01`) that is `NOSUPERUSER`, has a
  connection limit and statement timeouts, owns one schema per suffix (`kgs_01`,
  `isos_01`, `result_01`), has its `search_path` preset, and — crucially — is
  `VALID UNTIL` the course end date plus a grace period, so credentials expire on
  their own.

### Accounts, courses and seats

- **Sessions** are stateless JWTs stored in an **HttpOnly, Secure, SameSite=Lax**
  cookie. There is no token in JavaScript, so XSS cannot steal a session. A parallel
  `Authorization: Bearer` header is accepted for scripted access from the exercises.
- **Registration** is gated by a per-course enrolment key; there is no open sign-up.
  Registering does *not* claim a seat, so a mistyped registration burns nothing.
- **Claiming a seat** verifies the key again and takes the lowest free seat with
  `FOR UPDATE SKIP LOCKED`, so two people clicking at once get different seats.
- **The course calendar is the access switch.** A course runs from its start date
  through its end date plus a grace period. On exactly those days (Europe/Zurich) the seat
  credentials are valid **and** the database port is reachable from outside; editing a
  course's dates moves both at once.
- **Roles**: `student`, `instructor`, `admin`. Instructors see the course overview;
  admins manage courses. The first admin is bootstrapped from the environment on an
  empty instance and never re-created afterwards.
- **Session revocation**: changing a password moves a per-account cut-off timestamp
  to now, which invalidates every other outstanding session immediately (the caller
  gets a fresh cookie in the same response). Deleting an account is enforced on every
  request, because the user row is re-checked each time.

### Jobs and the worker

Uploads and conversions are slow, so they never run inside a request:

1. `POST /api/v1/jobs/…` validates the input and inserts a row in the `job` table.
2. One of the **worker** replicas claims the oldest queued job with
   `SELECT … FOR UPDATE SKIP LOCKED`, runs the tool as a subprocess built from an
   **argument list (never a shell string)**, streams stdout/stderr into `job.log` so
   the browser can follow along live, and writes any result into a shared volume.
3. The SPA polls `GET /api/v1/jobs/{id}` and stops as soon as the job is terminal.

Tools authenticate to PostgreSQL as **the participant's own seat role**, so what a
job may touch is decided by PostgreSQL grants, not by application logic. The worker
runs jobs under a scrubbed environment that contains **none** of the application
secrets. A worker that is restarted mid-job (a deploy, an OOM kill) requeues the
stranded job on startup; a job that repeatedly kills the worker is given up on after
three attempts. An hourly sweep enforces the retention windows (below).

Job kinds: `ogr2ogr`, `ili2pg_schemaimport`, `ili2pg_import`, `ili2pg_export`,
`ilivalidator`, `ili2py_diagram`, `umlt_setup`, `umlt_transform`.

### Semantic transformation (UMLT · mdWFS)

The page **Semantic transformation** implements element E of the model-driven data
transfer with restructuring. Two models and a source dataset are set up (`ili2c`
compiles, `ili2gpkg` loads the data one-to-one); the mapping between the models is
drawn — source classes left, target classes right, drag an attribute across — and is at
the same time a **UMLT** transformation model, shown as text (HUTN) and as XMI. Running
it is an **mdWFS `DoTransform`** request; the result is exported by `ili2gpkg`, checked
by `ilivalidator`, and served by an ordinary WFS. The report says what the mapping could
not carry over and what the target model asked for in vain — why a semantic
transformation is neither complete nor reversible.

UMLT and the mdWFS come from the research project mdWFS of ETH Zurich and TU Munich
(2006–2011); the grammar, the metamodel and the service interface are those of Peter
Staub's dissertation (ETH Zurich, 2009), the function catalogue that of Astrid
Fichtinger's (TU Munich, 2011). Neither was ever released as software; both are
implemented here from the published specifications, and the transformation model printed
in Staub's appendix F parses unchanged. Design, semantics and limits:
[`docs/ARCHITECTURE.md §5.4`](ARCHITECTURE.md); the people and the literature:
[`ACKNOWLEDGEMENTS.md`](../ACKNOWLEDGEMENTS.md).

### INTERLIS validation

Validation is the one job kind that needs **no seat and no database** — it checks a
*file* against its INTERLIS model, so a participant can validate before claiming
anything. Two design decisions make it more than a command-line wrapper:

- **An invalid file is a result, not a failed job.** `ilivalidator` exits non-zero on
  invalid data; the verdict lives in `validation_result.ok`, while `job.status` keeps
  the narrower meaning "did the tool run at all". Only a run with no verdict *and* a
  bad exit code is a failed job.
- **Findings are grouped by kind.** The parser blanks out every value-like token to
  compute a `group_key`, so the same mistake on 200 objects collapses into one entry
  with a count — which is also the lesson: that is one thing to fix, not 200. Each
  group carries an instructor-written hint, matched by regular expression against the
  raw message; the hints are **data** in the `validation_hint` table, editable during
  a course, not code.

Hint texts are calibrated against the exact wording of the pinned `ilivalidator`
version, so that version is bumped deliberately between courses, never during one.

### Data views and the CSV page

- **Data & map** (`/app/daten`) lists the seat's tables, draws geometries on a
  MapLibre map over an **OpenStreetMap basemap** (the one third-party request a map page
  makes, disclosed in the privacy policy), shows an attribute table, and offers a
  **read-only SQL console**. Every query runs
  on a connection opened as the seat's own role inside a read-only transaction with a
  statement timeout and a row cap — the database is the boundary, not a keyword
  blacklist.
- **CSV viewer** (`/app/csv`) parses, filters, sorts, aggregates and charts a CSV
  **entirely in the browser** with papaparse and a hand-drawn SVG chart. Nothing is
  uploaded, so there is no retention window and no consent question — real data can be
  inspected here without it becoming stored personal data. It is the deliberate
  counterpart to the INTERLIS tools: the same attribute data with no model, no types
  and no constraints, where the receiver has to *guess* what a column means.

---

## Security model

The database port is published to the internet on purpose (connecting QGIS to a real
PostGIS server is the course content), so the model is built around that:

- **TLS only.** `pg_hba.conf` accepts `hostssl` with `scram-sha-256`; plaintext is
  rejected. The superuser is unreachable from outside.
- **Least privilege.** Seat roles are `NOSUPERUSER NOCREATEDB NOCREATEROLE`, cannot
  connect to `interop_app`, cannot `CREATE` in `public`, and expire at course end.
  They can read and write only their own schemas — enforced by PostgreSQL.
- **Tools run as the participant.** `ogr2ogr`/`ili2pg` connect with the seat's own
  credentials, so a conversion can only reach what the participant can.
- **Conversion input is allow-listed.** `ogr2ogr` is restricted to a set of safe
  input drivers, so an uploaded VRT/GML cannot make GDAL read arbitrary local files
  (`/etc/passwd`, other users' uploads) or fetch remote URLs (SSRF). Network access
  from GDAL is disabled per job, and the tool subprocess is handed no application
  secrets.
- **No argument injection.** Model, dataset and layer names are validated and can
  never begin with `-`; every command is an argument list, never a shell string.
- **Abuse limits.** Failed sign-ins, registrations and seat claims are limited per account
  and per address; successful ones cost nothing, so a class behind one router is not locked
  out. Further: a limit on the anonymous consent endpoint; a per-user hourly cap on validation; argon2 password
  hashing runs off the event loop so a burst of logins cannot stall the API.
- **Headers.** Strict CSP, `X-Frame-Options: DENY`, `nosniff` and HSTS on both the
  SPA and the API. Scripts, styles, fonts and the map library are all served from this
  origin; only **images** may come from elsewhere (`img-src https:`), for map tiles.
  Check them on the live site with `curl -I`. They live in one file,
  `frontend/nginx-security-headers.conf`, which every nginx `location` includes — a
  `location` with an `add_header` of its own drops the inherited ones.
- **No open proxy.** Documents the OGC page has to read (capabilities, GeoJSON,
  coverages) are fetched by the API from an exact-match host allowlist, with redirects
  re-checked and a size cap, so `connect-src` stays `'self'`.
- **The database port follows the course calendar.** A `db-gate` service drops new
  connections from outside to 5432 on every day no course is running, so between
  courses the port is unreachable rather than merely useless. Locally the port stays on
  loopback (`HOST_BIND=127.0.0.1`).

Full detail is in [`docs/ARCHITECTURE.md`](ARCHITECTURE.md). Found a weakness?
Please report it privately — see [`SECURITY.md`](../SECURITY.md).

> **Repository boundary.** This repository contains *application code only*: **no IP
> addresses, no network topology, no firewall rules and no secrets** of any installation.
> Those belong to whoever runs one.

---

## Privacy and terms of use

- A cookie banner with **granular categories**; only the strictly-necessary session
  cookie is set before consent, and consent is recorded server-side with the policy
  version so it can be demonstrated. No analytics, no third-party fonts or CDNs, so
  "reject all" leaves a fully functional site.
- Data-subject rights are built in: `GET /api/v1/me/export` returns everything stored
  about the caller as JSON, and `DELETE /api/v1/me` removes the account, its uploads
  and jobs and rotates the seat password.
- **Retention is enforced**, not just promised: uploads and job outputs (and job
  rows, and orphaned output directories) are deleted after `FILE_RETENTION_DAYS`, and
  consent records after two years, by the worker's hourly sweep.
- IP addresses are never stored in clear — the consent log keeps only a salted hash.
- **Terms of use** (`/nutzungsbedingungen`) are accepted at registration with a box that is
  not pre-ticked; the version and the time are stored with the account. Older accounts,
  and everyone after `TERMS_VERSION` changes, are asked before the application opens, and
  no seat can be claimed without it.

**The licence covers the code; the terms cover an instance.** The MIT licence lets
anyone use the software. The imprint, the privacy policy and the terms of use speak for
whoever *runs* an instance — so nobody is named in the code. The operator comes from the
settings `OPERATOR_NAME`, `OPERATOR_PLACE`, `OPERATOR_EMAIL` and their optional companions
in `deploy/.env`:

- **Set**, the three pages show the texts shipped with the software, with the operator's
  details, and the terms are put to every account. Whoever sets them adopts those texts as
  their own — read them first and change what is not true for your operation.
- **Not set**, the pages say that the operator has provided no details, nobody is asked to
  agree to anything, and outgoing requests carry no contact address. That is the state of
  a development copy; outside development the service refuses to start without an
  operator.

---

## Updating a server from your workstation

Building on the server from a clone, as [above](../README.md#on-your-own-server), is all an
installation needs. For a server you update often there is a push-based alternative:
[`deploy/deploy-remote.ps1`](../deploy/deploy-remote.ps1) uploads a snapshot of the working
tree over SSH and builds there. The settings then live only in
`<shared dir>/deploy.env` on the server and are copied into the release at deploy time —
they never travel in the archive or the repository. It is the same file as `deploy/.env`
under another name; [`docs/CONFIGURATION.md`](CONFIGURATION.md#deployenv-or-deployenv)
shows how to create it.

```powershell
.\deploy\deploy-remote.ps1 -RemoteHost <user>@<host>             # build + restart
.\deploy\deploy-remote.ps1 -RemoteHost <user>@<host> -NoBuild    # restart only
```

> ### Database port — published once, opened by the calendar
>
> On a server set `HOST_BIND=0.0.0.0` once (the default `127.0.0.1` publishes the port on
> loopback only). From then on the **`db-gate`** service decides: it opens 5432 from a
> course's first day through the last day of its grace period and drops new outside
> connections on every other day. Giving participants access is therefore **setting the
> course dates** — no redeploy. `DB_GATE_MODE=open|closed` pins the state for maintenance.
> Details in [`docs/DNS_AND_EXPOSURE.md §3`](DNS_AND_EXPOSURE.md).

The data directory must be owned by uid `10001` (the API/worker user) or every write
fails at runtime while nothing fails at start; the stack's one-shot service `init-data`
sets this on every start. See [`docs/ARCHITECTURE.md §10`](ARCHITECTURE.md).

---

## Running a course

Sign in as admin → **Course management** → *New course*. In one step this creates the
group role, the login roles (`iat26_01` …), the schemas per suffix, the `search_path`,
and the role expiry date. Download the credentials as CSV, or let participants claim a
seat themselves with the enrolment key.

The course dates decide when participants can reach the database from QGIS: from the
first day through the last day of the grace period. **Edit** on the course card changes
dates, grace period, title, registration and the enrolment key; moving the end or the
grace period re-applies every seat's expiry in the same step.

The operational guide — taking participants in, running the course, and cleaning up
afterwards — is in [`docs/ADMIN_GUIDE.md`](ADMIN_GUIDE.md).

---

## Repository layout

```text
interop-platform/
├── README.md  LICENSE        # this file; MIT
├── ACKNOWLEDGEMENTS.md       # whose research, tools, data and teaching this builds on
├── THIRD_PARTY_NOTICES.md    # every bundled or downloaded component with its licence
├── CONTRIBUTING.md  SECURITY.md  CITATION.cff
│
├── docs/
│   ├── ARCHITECTURE.md       # design and rationale, DB layout, jobs, privacy
│   ├── TECHNICAL_OVERVIEW.md # security model, privacy, layout, updating a server
│   ├── CONFIGURATION.md      # deploy/.env step by step: create, check, change
│   ├── ADMIN_GUIDE.md        # creating courses, enrolling, operating, teardown
│   ├── DNS_AND_EXPOSURE.md   # DNS records, port exposure, TLS for PostgreSQL
│   └── assets/               # the logo (generated by frontend/scripts/build-icons.mjs)
│
├── backend/                  # FastAPI: auth, courses, jobs, data, privacy, validation
│   ├── app/routers/          # auth, courses, dbaccess, jobs, data, ogc, privacy, sparql, transform, validate
│   ├── app/services/         # provisioning, course_admin, db_access, ogc, tools, validation, umlt_jobs,
│   │                         # job_commands + local_commands (the command behind a job)
│   ├── app/services/umlt/    # UMLT: model reader, syntax, checker, engine, XMI, mdWFS, result WFS
│   ├── app/worker.py         # job worker
│   ├── app/ratelimit.py      # per-IP limits for the abuse-sensitive endpoints
│   ├── Dockerfile            # API (slim, no GDAL/Java)
│   └── Dockerfile.worker     # GDAL + JRE + ili2pg + ili2gpkg + ilivalidator + ili2c
│
├── mcp-geo-kurs/             # MCP server «geo-kurs» (own image; shares app/sparql_guard.py)
│
├── frontend/                 # React 19 + Vite + Mantine + MapLibre
│   ├── src/i18n/             # DE/EN message catalogues (de.ts is the source of truth)
│   ├── scripts/              # build-icons.mjs: the logo, as SVG and as every icon size
│   ├── nginx.conf            # SPA server; headers in nginx-security-headers.conf
│   └── eslint.config.js
├── db/
│   ├── init/                 # container init: databases, TLS, pg_hba
│   └── migrations/           # application schema, applied by the API at startup
├── deploy/                   # init_env.py, docker-compose.yml + overlays (local, standalone,
│   │                         # dev), Caddyfile, .env.example, deploy-remote.ps1
│   ├── db-gate/              # opens/closes the database port with the course calendar
│   ├── kg/  triplestore/     # knowledge graph: Ontop and Fuseki (ARCHITECTURE §5.5)
│   └── mcp/                  # role mcp_reader of the MCP server (setup-role.sh)
│
├── shared_data/              # submodule interop-data: models and transfer files; its README.md
│                             # there says where each file comes from and under which terms
└── scripts/  sql/            # LEGACY: the previous .bat / SQL toolchain (see below)
```

Migrations are **forward-only** and applied by the API at startup; never edit an
applied migration, add a new one. The **logo** — two different shapes that share a core,
two data models and what both can express — is defined as geometry in
`frontend/scripts/build-icons.mjs`, which writes the SVGs (`docs/assets/`,
`frontend/public/favicon.svg`) and every icon size from it. Change it there and re-run
the script; don't edit the outputs by hand. The logo was made for this project and is
under the same MIT licence as the code.

### The legacy scripts

`scripts/` and `sql/` hold the previous generation of the same job: Windows scripts
(`.bat` + `psql`) run by hand on the instructor's workstation. They stay runnable until
the platform has carried a full course; their documentation is in
[`scripts/README.md`](../scripts/README.md).

| Legacy | New |
| --- | --- |
| `scripts\generate_users.bat` | Course management → *New course* |
| `scripts\setup_database.bat` | container init `db/init/` |
| `scripts\reset_passwords.bat` | Course management → seat → *Reset password* |
| `scripts\generate_env_files.py` | **Database access** page (+ CSV download) |
| `scripts\import_data_to_schema.bat` | **INTERLIS (ili2pg)** page |
| `scripts\delete_course.bat` | Course management → *Delete* |
| Java/ili2pg on every laptop | inside the worker container, pinned version |
