# Interop — the open learning platform for geodata interoperability

![Interop](docs/assets/logo-wordmark.svg)

**Learn INTERLIS by doing it.** Import a federal data model into your own PostGIS
schema. Break a transfer file and read why the validator refuses it. Map one model onto
another and see what gets lost on the way. All of it in the browser — and for every step
the exact command, ready to run on your own machine.

**[Run it yourself](#run-it-yourself)** ·
**[Live course instance](https://interop.shackdata.com)** ·
**[Acknowledgements](ACKNOWLEDGEMENTS.md)** ·
MIT-licensed · German and English

---

## Where it comes from

The platform arose from the course **"Interoperability of Geographic Information Systems"
at ETH Zurich, Switzerland**. It teaches what that course teaches: how geodata gets from one
system to another without losing its meaning.

The principles apply everywhere. The examples are Swiss, because Switzerland handles its
official geodata in a particular way:

- **INTERLIS.** Switzerland describes its official geodata with a modelling language of its
  own. The conceptual model comes first, the transfer format is derived from it, and a
  validator holds every delivery to the model. For geodata under federal law, the minimal
  geodata models are written in INTERLIS.
- **Open-source tools made for it.** `ili2pg` and `ili2gpkg` (ili2db) bring models and data
  into a database and back, `ilivalidator` checks them, `ili2c` compiles the models. QGIS
  with the plugin Model Baker works on the same databases.
- **Real Swiss data.** The federal inventories of cultural property (KGS) and heritage sites
  (ISOS), in the Swiss coordinate system LV95.

**New to INTERLIS?** You need no prior knowledge of it, only an interest in geodata.

## Why this exists

INTERLIS is one of the most rigorous answers to the interoperability problem, and one of the
hardest to teach. Before a student meets the first idea, they need Java, the `ili2db` tools, a
PostGIS server, QGIS with Model Baker and a set of models that resolve. Too often the first
hours of a course go to installation, not to interoperability.

This platform takes that barrier away **without hiding the tools**:

- **A workspace instead of a setup.** Everyone gets a PostGIS database of their own, reachable
  from the browser, QGIS, pgAdmin and `psql`.
- **The real tools.** Each job shows its full command line, and **the same command for your own
  machine**, for PowerShell or bash, with every flag explained.
- **The whole chain.** From the conceptual model to the validated transfer, the database, the
  web service and the knowledge graph.
- **A method that existed only on paper.** The semantic transformation between two INTERLIS
  models (**UMLT** and the **model-driven WFS**, from a research project of ETH Zurich and TU
  Munich) runs here, rebuilt from the published specification. To our knowledge it is the only
  openly available implementation.

It is meant for universities, public offices, course providers and self-learners.

---

## Two ways to use it

![Local mode: one person on their own computer, without sign-in. Course mode: a lecturer and participants reach one server; everybody has an account and a database workspace.](docs/assets/two-modes.svg)

Preparing a course? The course mode also runs on your own computer, so you can
[try it there first](#for-a-class-try-the-course-mode-first).

---

## What you can do with it

![The page Data & map: a layer of the federal inventory of cultural property on the map, next to the list of the own tables](docs/assets/screenshot-map.png)

| | Page | What happens |
| --- | --- | --- |
| 🗄️ | **Database access** | The connection details of your own workspace for QGIS, pgAdmin or `psql` |
| 📥 | **INTERLIS (ili2pg)** | Turn a model into a database schema, import data, export it again |
| ✅ | **Validation** | Check a transfer file against its model; the report groups the findings by kind of problem |
| 🔁 | **Conversion** | `ogr2ogr` between GeoPackage, Shapefile, GeoJSON, GML, DXF, KML … |
| 🧩 | **Model diagram** | See an INTERLIS model as a UML class diagram |
| 🔀 | **Semantic transformation** | Draw the mapping between two models, run it, and validate the result |
| ⛓️ | **Full MDDTWR** | The whole chain of a model-driven data transfer with restructuring, from one GIS format to another |
| 🗺️ | **Data & map** | Your tables on a map, as a table, and in a read-only SQL console |
| 📊 | **CSV viewer** | The counterpart without a model, where the receiver has to guess |
| 🌐 | **OGC services** | Explore real WMS, WMTS, WFS and WCS services |
| 🕸️ | **Linked data** | SPARQL against Wikidata, your own Turtle or a knowledge graph of the federal inventories |

In the course mode, lecturers also create courses, hand out access and see who has validated
what.

**Optional: MCP access for language models.** An AI chat program can query the course data
through the platform's MCP server, and every number in its answer can be traced to a query.
No graphics card is needed, because the language model runs in the chat program and not on the
platform. You do need such a program with MCP support. No exercise on the other pages depends
on it.

---

## Run it yourself

You need Docker. The two modes in detail:

| | Local mode (the default) | Course mode |
| --- | --- | --- |
| **For** | yourself: trying it out, self-study | a class, an office, a training course |
| **Sign-in** | none; it opens ready to work | accounts, joined with an enrolment key |
| **Database** | one workspace, set up by itself | a workspace ("seat") per participant, expiring with the course |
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

Open the address the script printed, normally <http://localhost:8080>. Your database,
the INTERLIS tools and the example data are ready. Load the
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
[Terms of use and privacy](#terms-of-use-and-privacy)).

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

Two tabs of the linked-data page and the MCP server read a knowledge graph of the federal KGS
and ISOS inventories. It is built once, with the stack up (bash; on Windows in Git Bash or WSL):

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

Everything runs as one Docker Compose stack, on a laptop as on a server:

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

- **Slow work goes to the worker.** An import or a conversion is a job in a queue; the browser
  follows its log live.
- **PostgreSQL draws the boundaries.** Every tool runs with the participant's own database
  role, which can reach only its own schemas.
- **Access follows the course calendar.** On a server, the database port is open to
  participants only while a course runs.

More: [technical overview](docs/TECHNICAL_OVERVIEW.md) (security model, privacy, repository
layout, updating a server) · [architecture](docs/ARCHITECTURE.md) (design and reasons) ·
[configuration](docs/CONFIGURATION.md) · [running a course](docs/ADMIN_GUIDE.md) (German).

**Security problem found?** Please report it privately, see [`SECURITY.md`](SECURITY.md).

---

## Terms of use and privacy

The MIT licence covers the code. **Whoever runs a server for others is its operator** and
answers for its imprint, privacy policy and terms of use. The platform brings texts for all
three and fills in the operator from `deploy/.env`. Read them first and change what is not true
for you. The local mode has none of this, since nobody but you uses it.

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
- **The course** *Interoperability of Geographic Information Systems* at ETH Zurich,
  those who built up its exercises, and the students whose questions shaped this platform.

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
