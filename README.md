# Interop — the open learning platform for geodata interoperability

![Interop](docs/assets/logo-wordmark.svg)

**Learn INTERLIS by doing it.** Import a federal data model into your own PostGIS
schema. Break a transfer file and read why the validator refuses it. Map one model onto
another and see what gets lost on the way. All of it in the browser, with nothing to
install — and for every step the exact command, ready to run on your own machine.

**[Run it yourself](#run-it-yourself)** ·
**[Live course instance](https://interop.shackdata.com)** ·
**[Acknowledgements](ACKNOWLEDGEMENTS.md)** ·
MIT-licensed · German and English

---

## Why this exists

Switzerland describes its official geodata with **INTERLIS**: the conceptual model comes
first, the transfer format is derived from it, and a validator holds every delivery to
the model. For geodata under federal law, the minimal geodata models are written in
INTERLIS. It is one of the most rigorous answers to the interoperability problem there
is — and one of the hardest to teach.

Before a student meets the first idea, they need Java, the `ili2db` tools, a PostGIS
server, QGIS with Model Baker and a set of models that resolve. Too often the first hours
of a course go to installation, not to interoperability.

This platform takes that barrier away **without hiding the tools**:

- **A seat instead of a setup.** Every participant gets a personal PostGIS role with
  private schemas, reachable from QGIS, pgAdmin and `psql` — and the INTERLIS tools in the
  browser, pinned to one version for the whole class.
- **The real tools, unwrapped.** A job here is `ili2pg`, `ilivalidator`, `ili2c` or
  `ogr2ogr` with its full command line in the log. Under it stands **the same command for
  your own machine**, for PowerShell or bash, every flag explained
  ([how](#the-command-behind-every-job)).
- **The whole chain in one place.** From the conceptual model to the validated transfer,
  the database, the OGC service, the knowledge graph and the tool a language model calls —
  one dataset, followed all the way through.
- **A method that existed only on paper.** The semantic transformation between two
  INTERLIS models — the language **UMLT** and the **model-driven WFS** of the ETH Zurich /
  TU Munich project mdWFS — was specified in dissertations and never released as software.
  Here it runs, rebuilt from the published specification: draw the mapping, execute it,
  validate the result. To our knowledge it is the only openly available implementation.

### Where it fits in INTERLIS education

The platform was built for the course *Interoperability of GIS* at ETH Zurich and is
meant for everyone who teaches or learns the Swiss way of exchanging geodata:

| Who | What they get |
| --- | --- |
| **Universities and universities of applied sciences** | A course in a box: seats that expire with the course, example data, validation hints written by the lecturer, an overview of who has validated what |
| **Federal, cantonal and municipal offices** | A safe practice environment for staff who will receive and deliver INTERLIS data — on a server of their own |
| **Course providers and associations** | A neutral, vendor-independent stage for the reference tools, without a licence to buy |
| **Self-learners** | The whole stack on a laptop with Docker, including the example data |

It does not replace QGIS with Model Baker or the command line — it is the **third way to
the same result**, next to them. The course teaches all three, and the platform shows
students something on top: that a service like this can be put in front of people who
will never open a terminal.

> **Free means the code.** The instance at interop.shackdata.com belongs to running
> courses and needs an enrolment key. The software is free for everybody: clone it, run
> it, adapt it, teach with it.

---

## Contents

- [What you can do with it](#what-you-can-do-with-it)
- [The command behind every job](#the-command-behind-every-job)
- [Run it yourself](#run-it-yourself)
- [How it works](#how-it-works)
- [Security model](#security-model)
- [Privacy and terms of use](#privacy-and-terms-of-use)
- [Updating a server from your workstation](#updating-a-server-from-your-workstation)
- [Running a course](#running-a-course)
- [Repository layout](#repository-layout)
- [Testing](#testing)
- [Contributing](#contributing)
- [Acknowledgements](#acknowledgements)
- [Licence and citation](#licence-and-citation)

---

## What you can do with it

A participant, from the browser:

| | Page | What happens |
| --- | --- | --- |
| 🗄️ | **Database access** | Claim a seat: a personal PostgreSQL login role and private schemas, with the connection details for QGIS, pgAdmin or `psql` |
| 📥 | **INTERLIS (ili2pg)** | Turn a model into a database schema, import catalogues and data, export again as XTF |
| ✅ | **Validation** | Check a transfer file against its model with `ilivalidator`; the report groups findings by *kind* of problem and carries hints written by the lecturer |
| 🔁 | **Conversion** | `ogr2ogr` between GeoPackage, Shapefile, GeoJSON, GML, DXF, KML … or straight into the own PostGIS schema |
| 🧩 | **Model diagram** | An INTERLIS model as a UML class diagram (`ili2c` → `ili2py` → mermaid) |
| 🔀 | **Semantic transformation** | Draw the mapping between two models or write it as UMLT, run it as an mdWFS `DoTransform`, get a target dataset that validates — as XTF, INTERLIS-GML, GeoPackage and through a WFS |
| ⛓️ | **Full MDDTWR** | The whole chain of the model-driven data transfer with restructuring: a shapefile or GeoPackage in, another format out, two models and a validation on each side in between |
| 🗺️ | **Data & map** | The own tables on a map, as an attribute table, and in a read-only SQL console |
| 📊 | **CSV viewer** | Filter, sort and chart a CSV entirely in the browser — the counterpart with no model, where the receiver has to guess |
| 🌐 | **OGC services** | Read `GetCapabilities` of real WMS/WMTS/WFS/WCS services, put layers on a map, build `GetMap` by hand — including the axis-order trap |
| 🕸️ | **Linked data** | SPARQL against Wikidata, against own Turtle, and against a knowledge graph of the federal KGS and ISOS inventories with GeoSPARQL — once virtual over PostGIS (Ontop), once in a triple store (Jena Fuseki) |
| 🤖 | **MCP access** | Give a language model geo tools: a chat client calls the server «geo-kurs» at `/mcp`, and every number in its answer can be traced to a tool call |

Lecturers additionally get course management (create, edit and delete courses, reset seat
passwords, download credentials as CSV) and a live overview of who has validated what.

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
([`backend/app/services/job_commands.py`](backend/app/services/job_commands.py)), so the
two cannot drift apart. Details: [`docs/ARCHITECTURE.md §5.0`](docs/ARCHITECTURE.md).

---

## Run it yourself

The platform is one Docker Compose stack, configured by one file. It has two modes with the
same exercises and tools:

| | Local mode (the default) | Course mode |
| --- | --- | --- |
| **For** | yourself: trying it out, self-study | a class, an office, a training course |
| **Sign-in** | none; it opens ready to work | accounts, joined with an enrolment key |
| **Database** | one workspace, set up by itself | a seat per participant, expiring with the course |
| **Runs on** | your own computer only | your own server, or your computer to prepare a course |
| **Create it with** | `init_env.py` | `init_env.py --course` or `--server` |

In both modes [`deploy/init_env.py`](deploy/init_env.py) writes `deploy/.env`: it
generates every secret and fills in the mode; the stack starts with the same command.
The script needs Python 3 and nothing else; an existing `deploy/.env` is never overwritten.
`python deploy/init_env.py --check` says whether the file is complete.

> **New here?** [`docs/CONFIGURATION.md`](docs/CONFIGURATION.md) walks through the file: what
> to fill in, what to leave alone, how to change it later.

### Get the code

```bash
git clone --recurse-submodules https://github.com/jschito/interop-platform.git
cd interop-platform
```

The models and example data are a repository of their own,
[`interop-data`](https://github.com/jschito/interop-data), included here as the submodule
`shared_data/`. Cloned without `--recurse-submodules`? Run `git submodule update --init`.
GitHub's ZIP download does not contain it, so prefer `git clone`.

### On your own computer

```bash
python deploy/init_env.py
docker compose --env-file deploy/.env up -d --build      # the first build takes several minutes
```

Open the address the script printed, normally <http://localhost:8080>. There is no sign-in, no course and no key: your database, the
INTERLIS tools, the validator and the example data are ready. Load the
[federal data](#federal-data-for-the-exercises) once for the exercises that use it. Only the
knowledge graph needs [one more step](#knowledge-graph-and-mcp-server-optional).

- **A port is taken?** The script then picks the next free one and prints the address to open.
  To choose yourself: `python deploy/init_env.py --web-port 8090 --db-port 55432`.
- **QGIS, pgAdmin, `psql`** reach the database at `localhost`, port 5432 (or the one the
  script named), with
  `sslmode=require` (the certificate is self-signed, so not `verify-full`).
- **No Python?** `docker run --rm -v "$PWD:/w" -w /w python:3.12-alpine python deploy/init_env.py`
  writes the same file.
- **Only you can reach it.** Without a sign-in, whoever reaches the platform owns it. So it
  listens on this computer only, and refuses to start in this mode anywhere else.

### For a class: try the course mode first

```bash
python deploy/init_env.py --course
docker compose --env-file deploy/.env up -d --build
```

This is the platform as participants see it, still on your computer. Sign in as
`admin@example.org`; the password is `BOOTSTRAP_ADMIN_PASSWORD` in `deploy/.env`. Create a
course under **Courses**; its enrolment key lets participants register and claim a seat.
Already running the local mode? [Switching](docs/CONFIGURATION.md#switch-between-the-two-modes)
keeps your data.

### On your own server

You need Docker, a DNS name, and ports 80 and 443. A server always runs in the course mode.

```bash
python deploy/init_env.py --server interop.example.org --admin-email you@example.org \
  --operator-name "Your organisation" --operator-place "Bern, Schweiz" \
  --operator-email you@example.org
docker compose --env-file deploy/.env up -d --build
```

Point a DNS record for the host name at the machine and let ports 80 and 443 through; Caddy
obtains and renews the certificate. Add `--traefik` if the host already runs Traefik: the
stack then joins its network instead (`TRAEFIK_NETWORK`, `TRAEFIK_ENTRYPOINT`,
`TRAEFIK_CERTRESOLVER` in `deploy/.env`). The data lives under `DATA_ROOT`
(`/data/interop` unless `--data-root` says otherwise) — that folder is what to back up.

**You are the operator.** The imprint, the privacy policy and the terms of use speak for
whoever runs an instance, so the service does not start on a server without
`OPERATOR_NAME`, `OPERATOR_PLACE` and `OPERATOR_EMAIL`. Read the texts before anyone
registers and change what is not true for you (see
[Privacy and terms of use](#privacy-and-terms-of-use)).

Participants connect QGIS to the database directly, so its port can be opened to the
internet — only on the days a course runs. That is one setting and is described in
[`docs/DNS_AND_EXPOSURE.md`](docs/DNS_AND_EXPOSURE.md); until then the port stays on
loopback.

### Federal data for the exercises

Some exercises use the federal inventories of cultural property (KGS) and heritage sites
(ISOS). They are not part of this software. Open **Federal data** in the menu (in a
course, as administrator) and press **Download**: the server fetches them from the federal geodata
service, compares the published checksum, validates them and makes them available to
everybody on your instance. Without internet access, upload the ZIP files there instead.
The same on the command line, with the stack up:

```bash
docker compose --env-file deploy/.env exec worker python3 -m app.services.federal_data kgs isos
```

The data remains subject to the terms of the two federal offices; the page links to them.
**Commercial use of ISOS needs the permission of the Federal Office of Culture.**

### Knowledge graph and MCP server (optional)

The linked-data page and the MCP server read a knowledge graph of the federal KGS and ISOS
inventories. It is built once, with the stack up (bash; on Windows in Git Bash or WSL):

```bash
bash deploy/kg/load-reference.sh        # gets and imports both inventories, builds the graph, creates the roles
```

Everything else works without it.

### Developing

```bash
python deploy/init_env.py --dev
docker compose --env-file deploy/.env up -d --build      # database, API, worker
cd frontend && npm install && npm run dev                # Vite at http://localhost:5173
```

Node.js ≥ 22 (Vite 8 requires `^20.19 || >=22.12`). The API docs are at
<http://localhost:8000/docs>. If something owns port 8000, set `API_DEV_PORT` in
`deploy/.env` and start Vite with `VITE_DEV_API=http://localhost:<port>`.

---

## How it works

### Architecture

Everything runs as one Docker Compose stack behind a reverse proxy — a Traefik the host
already runs (shown here), or the Caddy the stack brings along.

```text
                         ┌──────────── host, Docker ─────────────────┐
Browser ──HTTPS:443──►  Traefik  ──►  interop-web    (nginx + React)  │
                        (shared)  ──►  interop-api    (FastAPI)        │
                                            │                         │
QGIS / pgAdmin ──TLS:5432───────────────────┼──►  interop-db           │
  (per-seat role)                           │      PostgreSQL 16       │
                                       interop-worker × N              │
                                       (GDAL + JRE + ili2pg)           │
                        └────────────────────────────────────────────┘
```

| Service | Image / build | Public | Role |
| --- | --- | --- | --- |
| `interop-web` | `frontend/` (nginx) | via Traefik | React 19 + Vite + Mantine SPA |
| `interop-api` | `backend/Dockerfile` | via Traefik, `PathPrefix(/api)` | FastAPI + asyncpg; auth, courses, jobs, data |
| `interop-worker` | `backend/Dockerfile.worker` | **no** | same code on a GDAL + JRE base; runs the tools |
| `interop-db` | `postgis/postgis:16-3.4` | port published **only during a course** | two databases (see below) |

The knowledge graph (Ontop, Jena Fuseki) and the MCP server are further private services;
see [`docs/ARCHITECTURE.md §5.5–5.6`](docs/ARCHITECTURE.md).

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
[`docs/ARCHITECTURE.md §5.4`](docs/ARCHITECTURE.md); the people and the literature:
[`ACKNOWLEDGEMENTS.md`](ACKNOWLEDGEMENTS.md).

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

Full detail is in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md). Found a weakness?
Please report it privately — see [`SECURITY.md`](SECURITY.md).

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

Building on the server from a clone, as [above](#on-your-own-server), is all an
installation needs. For a server you update often there is a push-based alternative:
[`deploy/deploy-remote.ps1`](deploy/deploy-remote.ps1) uploads a snapshot of the working
tree over SSH and builds there. The settings then live only in
`<shared dir>/deploy.env` on the server and are copied into the release at deploy time —
they never travel in the archive or the repository. It is the same file as `deploy/.env`
under another name; [`docs/CONFIGURATION.md`](docs/CONFIGURATION.md#deployenv-or-deployenv)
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
> Details in [`docs/DNS_AND_EXPOSURE.md §3`](docs/DNS_AND_EXPOSURE.md).

The data directory must be owned by uid `10001` (the API/worker user) or every write
fails at runtime while nothing fails at start; the stack's one-shot service `init-data`
sets this on every start. See [`docs/ARCHITECTURE.md §10`](docs/ARCHITECTURE.md).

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
afterwards — is in [`docs/ADMIN_GUIDE.md`](docs/ADMIN_GUIDE.md).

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
[`scripts/README.md`](scripts/README.md).

| Legacy | New |
| --- | --- |
| `scripts\generate_users.bat` | Course management → *New course* |
| `scripts\setup_database.bat` | container init `db/init/` |
| `scripts\reset_passwords.bat` | Course management → seat → *Reset password* |
| `scripts\generate_env_files.py` | **Database access** page (+ CSV download) |
| `scripts\import_data_to_schema.bat` | **INTERLIS (ili2pg)** page |
| `scripts\delete_course.bat` | Course management → *Delete* |
| Java/ili2pg on every laptop | inside the worker container, pinned version |

---

## Testing

```bash
cd backend  && python -m pytest        # pure tests, no database needed
cd frontend && npx tsc -b && npx eslint . && npm run build
```

---

## Contributing

Corrections, validation hints, exercises, translations (French and Italian would open
the platform to the whole country) and code are welcome. How to set up, what the
conventions are and what a pull request needs: [`CONTRIBUTING.md`](CONTRIBUTING.md).

---

## Acknowledgements

This platform connects the work of many people; its own code is the smaller part.

- **INTERLIS** — KOGIS at swisstopo, and everyone who has shaped the standard.
- **The INTERLIS tools** `ili2db`, `ilivalidator` and `ili2c` — Claude Eisenhut,
  Eisenhut Informatik AG.
- **UMLT and the mdWFS** — the mdWFS project of ETH Zurich and TU Munich; above all the
  dissertations of **Peter Staub** (2009) and **Astrid Fichtinger** (2011), and the work
  of Andreas Donaubauer, Hans Rudolf Gnägi, Tatjana Kutzner, Andreas Morf, Matthäus
  Schilcher, Florian Straub and their colleagues.
- **GDAL/OGR, PostgreSQL, PostGIS, QGIS, Model Baker, ili2py, Ontop, Apache Jena,
  MapLibre** and the other open-source projects this stack is made of.
- **The data** — the Federal Office of Culture (ISOS), the Federal Office for Civil
  Protection (KGS), swisstopo, the cantons, the City of Zurich, BKG, OpenStreetMap and
  Wikidata.
- **The course** *Interoperability of GIS* at ETH Zurich, those who built up its
  exercises, and the students whose questions shaped this platform.

The full list, with what each contribution is and the literature, is in
[`ACKNOWLEDGEMENTS.md`](ACKNOWLEDGEMENTS.md) and on the platform itself under
`/danksagung`. Someone missing or named wrongly? Please say so.

---

## Licence and citation

Source code: **MIT** (see [`LICENSE`](LICENSE)) — provided *as is*, without warranty
of any kind.

Not covered by that licence:

- the **tools and libraries** the stack downloads or builds on — each under its own
  licence, listed in [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md);
- the **models and data** in `shared_data/` and the federal inventories (ISOS, KGS) you download — the
  INTERLIS test datasets, the open data of the City of Zurich and the course material of
  third parties, each under the terms of its owner; see
  [`interop-data`](https://github.com/jschito/interop-data#readme). The same holds for the
  compiled copies of these models in `backend/tests/fixtures/umlt/`;
- the **public services** queried live (swisstopo, geodienste.ch, Kanton Zürich, BKG,
  OpenStreetMap, Wikidata).

If you use the platform in teaching or research, a reference is appreciated — see
[`CITATION.cff`](CITATION.cff). Please cite the original work on UMLT and the mdWFS as
well; it is listed in the acknowledgements.

## Contact

Questions, errors and ideas: please open an [issue](https://github.com/jschito/interop-platform/issues).
Security problems: report them privately, as described in [`SECURITY.md`](SECURITY.md).

Developed by Joram Schito ([@jschito](https://github.com/jschito)).
Whoever runs a copy of the platform is named in its imprint; questions about an account or
a course go there.
