# DNS and network exposure

What the application needs from the network. **Deliberately generic:** it names no
addresses, no devices and no firewall rules — those belong to your network, not to the
software. `interop.example.org` stands for your host name (`APP_HOST`).

---

## 1. DNS

| Name | Type | Required | Purpose |
| --- | --- | --- | --- |
| `interop.example.org` | A (or CNAME) | **yes** | web interface **and** API — the API is `/api` on the same host |
| `db.interop.example.org` | A (or CNAME) | optional | what participants enter in QGIS (`COURSE_DB_PUBLIC_HOST`); without it they enter the first name |

Both point at the same endpoint. There is **no separate `api.` record**: one host means one
certificate, one origin and no CORS.

If the site's other names are `CNAME`s onto a dynamic-DNS hostname, use `CNAME` here too.
TTL 300 while setting up.

## 2. Ports

| Port | Used for | Needed |
| --- | --- | --- |
| 443 | web interface, API, certificate issuance | always |
| 80 | HTTP→HTTPS redirect, ACME fallback | always |
| 5432 | QGIS / pgAdmin / psql from participants | only while a course runs |

Everything except direct database access works with 80 and 443 alone.

## 3. `HOST_BIND` and the database gate — what decides that 5432 is reachable

Two things decide it, and only one of them changes during the year.

1. **`HOST_BIND=0.0.0.0`** publishes the port on every interface, and stays set. With the
   default `127.0.0.1` the container publishes 5432 on loopback only and nothing below
   matters — a deploy that forgets to think about exposure still binds to loopback.
2. **The `db-gate` service** opens and closes the published port with the course calendar:
   from a course's first day through the last day of its grace period — exactly the days on
   which that course's seat credentials are valid. On every other day the host drops new
   connections from outside before they reach the container. The gate reads the calendar
   from `GET /api/v1/public/db-access` (through the reverse proxy on loopback, so it holds no
   credentials) and writes a single iptables chain, `INTEROP-DB-GATE`, jumped to from
   `DOCKER-USER` — see [deploy/db-gate/gate.sh](../deploy/db-gate/gate.sh).

Giving participants access is therefore **setting the course dates** in the course
administration — no environment edit, no redeploy. A port forward on your router or
firewall can stay in place all year: between courses the host itself refuses the
connection. The gate needs a Linux host with iptables; the local stack does not start it.

```bash
# the port is published permanently
HOST_BIND=0.0.0.0

# the gate follows the calendar; pin it for maintenance
DB_GATE_MODE=auto      # or: open | closed
```

What the gate is doing right now:

```bash
docker logs --tail 20 interop-db-gate-1
curl -s https://interop.example.org/api/v1/public/db-access
```

Three behaviours worth knowing. It **keeps its last state** when it cannot read the calendar
(a deploy, an API restart). Only on a host that has never seen it — first start, or after a
reboot — does it start **closed** and ask again every ten seconds. And it drops **new**
connections only: a QGIS session that is open when a window closes finishes on its own; the
credentials expire at that moment anyway.

After redeploying, confirm what is actually bound:

```bash
docker compose --env-file deploy/.env ps
#  db   ...   0.0.0.0:5432->5432/tcp      <- published
#  db   ...   127.0.0.1:5432->5432/tcp    <- loopback only
```

Non-standard port: set `DB_PUBLISHED_PORT=55432` and forward that port instead. Participants
then connect with `port=55432`. It removes background scan noise, not risk.

**Verify from outside the local network** — a mobile hotspot, never from the same LAN, where
loopback or hairpin NAT can make a broken rule look like it works:

```bash
psql "host=db.interop.example.org port=5432 dbname=interop_course user=<seat> sslmode=require"
```

- password prompt or successful login → the whole path works
- `Connection refused` → `HOST_BIND` or a rule on your router or firewall is missing
- `no pg_hba.conf entry … no encryption` → correct behaviour; the client tried plaintext and
  the server refused

## 4. Why publishing this port is defensible

The general rule "never publish database ports" exists for good reasons. This deployment is
a deliberate exception, because connecting a real GIS client to a real PostGIS server is the
subject of the course. What makes it acceptable:

- The container is created fresh per course and holds public federal inventory data plus
  participants' exercise output — nothing whose loss is worse than reprovisioning.
- TLS is mandatory: `pg_hba.conf` contains `hostssl` entries only, so a plaintext connection
  is refused rather than silently accepted.
- The superuser is rejected over the network entirely.
- Participant roles are `NOSUPERUSER NOCREATEDB NOCREATEROLE` and carry `VALID UNTIL`, so
  they stop working after the course without anyone having to remember.
- Application data (accounts, password hashes, job history) lives in a **separate database**
  that participant roles cannot connect to.
- Per-role connection limits and statement timeouts bound the damage a single seat can do.
- It is meant to be switched off again between courses.

## 5. TLS for the database connection

The container generates a self-signed certificate on first start. That satisfies
`sslmode=require` — the connection is encrypted — but not `sslmode=verify-full`, which also
checks the server's identity.

To support `verify-full`, supply a certificate for the database hostname and point
`DB_SSL_CERT_FILE` / `DB_SSL_KEY_FILE` at it, then restart the database container. Any
certificate valid for that name works; obtaining it from the same ACME setup that serves the
web interface is the least additional machinery.

Until then, hand out `sslmode=require`.

## 6. Handout for participants

```text
Host:      db.interop.example.org
Port:      5432
Database:  interop_course
User:      <course>_<nn>          e.g. iat26_07
Password:  shown at https://interop.example.org after claiming a seat
SSL mode:  require
```
