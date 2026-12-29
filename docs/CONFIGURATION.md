# Configuration — the env file, step by step

One file configures an installation: **`deploy/.env`**. It does not exist after cloning,
because it holds passwords and is never committed. You create it once with a script.

- [Create it](#create-it)
- [What you decide, and what you leave alone](#what-you-decide-and-what-you-leave-alone)
- [Switch between the two modes](#switch-between-the-two-modes)
- [Change a setting later](#change-a-setting-later)
- [`deploy/.env` or `deploy.env`?](#deployenv-or-deployenv)
- [Update to a new release](#update-to-a-new-release)
- [When something does not work](#when-something-does-not-work)

## Create it

Run everything from the root of the repository, cloned with `--recurse-submodules`. You
need Python 3 and Docker.

**1. Write the file.** For yourself, on your own computer (the *local mode*: no sign-in, no
courses):

```bash
python deploy/init_env.py
```

On your own computer, but with accounts, courses and seats (the *course mode*), for example
to prepare a class:

```bash
python deploy/init_env.py --course
```

For a server, always in the course mode (one line; replace the values):

```bash
python deploy/init_env.py --server interop.example.org --admin-email you@example.org --operator-name "Your organisation" --operator-place "Bern, Schweiz" --operator-email you@example.org
```

Add `--traefik` if the server already runs Traefik, and `--db-host db.example.org` if the
database gets a host name of its own. `--help` lists the rest.

**2. Check it.** This prints what is missing, and never a password:

```bash
python deploy/init_env.py --check
```

**3. Start.**

```bash
docker compose --env-file deploy/.env up -d --build
```

**4. Open the address** the script printed. The local mode opens ready to work. In the course
mode, sign in with `BOOTSTRAP_ADMIN_EMAIL` and `BOOTSTRAP_ADMIN_PASSWORD` from the file.
Change the password on the platform, then empty `BOOTSTRAP_ADMIN_PASSWORD` in the file: it is
only used while the instance has no administrator.

**5. Back the file up**, somewhere other than next to the data. Without
`APP_ENCRYPTION_KEY`, the stored seat passwords cannot be read any more.

## What you decide, and what you leave alone

On your own machine there is nothing to fill in. On a server, these are yours:

| Setting | What to enter | Example |
| --- | --- | --- |
| `APP_HOST` | Host name of the web interface; its DNS record points at the server | `interop.example.org` |
| `COURSE_DB_PUBLIC_HOST` | Host name participants enter in QGIS. May be the same as `APP_HOST` | `db.interop.example.org` |
| `OPERATOR_NAME`, `OPERATOR_PLACE`, `OPERATOR_EMAIL` | Who runs the instance. Shown in the imprint, the privacy policy and the terms of use. **Required** | `Your organisation`, `Bern, Schweiz`, `you@example.org` |
| `OPERATOR_LEGAL_FORM`, `OPERATOR_OWNER`, `OPERATOR_REGISTER_NO`, `…_EN` | More details for the imprint. Optional | `Verein` |
| `BOOTSTRAP_ADMIN_EMAIL` | Sign-in of the first administrator | `you@example.org` |
| `DATA_ROOT` | Folder for the database, uploads and results: the one to back up | `/data/interop` |
| `HOST_BIND` | `127.0.0.1`: the database is reachable from the server only. `0.0.0.0`: participants can connect while a course runs, see [DNS_AND_EXPOSURE.md](DNS_AND_EXPOSURE.md) | `127.0.0.1` |
| `WORKER_REPLICAS` | How many imports, conversions and validations run at the same time; the others wait in a queue. Importing the KGS inventory (schema, catalogue, data) takes about 50 seconds of one worker, so 30 participants with 2 workers need about 13 minutes until the last one is done. Each worker may use 3 GB of memory and 2 CPUs | `2` |

**Generated for you; do not edit:** `POSTGRES_SUPERUSER_PASSWORD`, `APP_DB_PASSWORD`,
`KG_DB_PASSWORD`, `MCP_DB_PASSWORD`, `MCP_SERVICE_KEY`, `JWT_SECRET`,
`APP_ENCRYPTION_KEY`, `IP_HASH_SALT`.

**Derived from `APP_HOST`:** `PUBLIC_BASE_URL`. Set it only if the address has a port.

**`PRIVACY_POLICY_VERSION` and `TERMS_VERSION`** are the dates of the two texts. Enter a new
date when you change a text: the platform then shows the cookie notice again, or asks every
account to accept the terms again.

Everything else (limits, timeouts, time zone, ports) has a working default and is explained
next to the setting in [`deploy/.env.example`](../deploy/.env.example).

## Switch between the two modes

`PLATFORM_MODE` in `deploy/.env` is `local` or `course`. Change it and run the start command
again; accounts, databases and files stay.

**From local to course.** Sign in with `BOOTSTRAP_ADMIN_EMAIL` and
`BOOTSTRAP_ADMIN_PASSWORD` from the file. Your workspace appears as the course *My workspace*
(code `local`), which nobody can join. It owns the schemas `kgs_01`, `isos_01` and
`result_01`. A new course with the same schema suffixes would need the same names, so give the
course other suffixes, or delete *My workspace* and the data in it.

**From course to local.** The platform opens as the first administrator. A seat that
administrator holds in a running course is used; otherwise a workspace is created. Courses and
the data of the participants stay stored, but nobody can sign in.

The local mode has no sign-in, so whoever reaches it owns it. The API therefore refuses to
start with `PLATFORM_MODE=local` unless `ENVIRONMENT=dev`, `WEB_BIND` is `127.0.0.1` and
`PUBLIC_BASE_URL` is on `localhost`. A file without `PLATFORM_MODE` runs in the course mode.

## Change a setting later

Edit `deploy/.env`, run `--check`, then run the start command again. Compose recreates the
containers that are affected; `docker compose restart` does **not** read the file again.

Three settings cannot be changed this way once the platform holds data:

- the **database passwords** are written into the database at the first start. Changing the
  file alone locks the API out;
- **`APP_ENCRYPTION_KEY`** decrypts the stored seat passwords;
- **`DATA_ROOT`**: stop the stack and move the folder first, or it starts empty.

## `deploy/.env` or `deploy.env`?

They have the same content. The name depends on how the release reaches the server.

| You… | The file is |
| --- | --- |
| clone the repository on the machine and start it there (the normal case) | `deploy/.env` in the clone |
| push releases from a workstation with `deploy/deploy-remote.ps1` | `/srv/interop/shared/deploy.env` **on the server** |

You need `deploy.env` only for the second way. The script copies it to `deploy/.env` in
each release, so a new release cannot overwrite your settings. Create it once:

```bash
python deploy/init_env.py --server interop.example.org --traefik --admin-email you@example.org --operator-name "Your organisation" --operator-place "Bern, Schweiz" --operator-email you@example.org --output deploy.env
python deploy/init_env.py --check deploy.env
scp deploy.env you@your-server:/srv/interop/shared/deploy.env
ssh you@your-server chmod 600 /srv/interop/shared/deploy.env
```

Then delete the local copy, or keep it in a password manager. Later changes are made in
the file on the server, followed by a deploy.

## Update to a new release

A release can bring new settings. Your file is never rewritten, so compare it after updating
the code:

```bash
git pull --recurse-submodules
python deploy/init_env.py --check
```

`ERROR` lines must be fixed before the start. `note` lines list, among other things, the
settings your file does not have yet; their defaults apply.

## When something does not work

| You see | Reason and remedy |
| --- | --- |
| `couldn't find env file` | `deploy/.env` does not exist yet, or you are not in the root of the repository |
| `… exists already and is left untouched` | The file is there. Edit it. `--force` creates new secrets and is only right while there is no data |
| The `api` container restarts; its log says `OPERATOR_NAME, … must be set` | Fill in the three operator settings |
| The `api` log says `PLATFORM_MODE=local has no sign-in` | The local mode is for your own computer only. Set `PLATFORM_MODE=course` for a server or for other people |
| The browser shows `Invalid host header` | The local mode answers on `localhost` and `127.0.0.1` only |
| The `api` log says `password authentication failed` | `deploy/.env` is newer than the database: it was recreated although `DATA_ROOT` already held data. Restore the old file |
| The platform offers no course files or examples | `shared_data/` is empty: `git submodule update --init` |
| `port is already allocated` | Another program uses the port: change `WEB_PORT` or `DB_PUBLISHED_PORT` |
| Participants see a wrong host in their connection details | `COURSE_DB_PUBLIC_HOST` |

Read the log of the API with `docker compose --env-file deploy/.env logs api`.
