# Security

This platform gives course participants a login to a real PostgreSQL server and runs
conversion tools on files they upload. A weakness here can expose other participants'
work, so reports are taken seriously — thank you for making one.

## Reporting a vulnerability

**Please do not open a public issue.** Use GitHub's
[private vulnerability report](https://github.com/jschito/interop-platform/security/advisories/new) — only the
maintainer sees it — with:

- what you found and where (URL, endpoint or file);
- how to reproduce it — the request, the uploaded file, the role you were signed in as;
- what you think an attacker gains.

You will get an answer from a person. The project is maintained by one person next to
other work, so allow a few working days for the first reply. If the report is confirmed,
you will be told when the fix is deployed, and credited in the change if you wish.

## What is in scope

- The code in this repository: API, worker, web interface, MCP server, database
  initialisation and the Compose files.
- The instance at interop.shackdata.com — within the limits below.

Especially welcome: ways for a participant to read or change another participant's
schemas, uploads or jobs; ways to reach the application database from a seat role; ways
to make a tool (`ogr2ogr`, `ili2pg`, `ilivalidator`) read files or reach hosts it should
not; injection into a command line or a SPARQL/SQL guard; session or token handling.

## Testing the live instance

The live instance carries running courses. If you test there:

- use only an account and a seat that were given to you;
- stop at the proof — do not read, change or delete other people's data;
- no denial-of-service tests, no automated scanning, no social engineering.

It is easier, and safer for everyone, to test a local copy: the whole stack runs on a
laptop (see the README, *Run it yourself*).

## What the repository deliberately does not contain

No IP addresses, no network topology, no firewall rules and no secrets. If you find one
in the code or in the history, that is a finding — please report it the same way.

## Supported versions

Only the current `main` branch is maintained. There are no release branches; fixes go
to `main` and from there to the live instance.

## Operators of their own copy

Whoever runs a copy is responsible for its security: the secrets in `deploy/.env`, the
exposure of the database port, the TLS certificates and the updates of the base images.
The security model and its assumptions are described in
[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) and
[`docs/DNS_AND_EXPOSURE.md`](docs/DNS_AND_EXPOSURE.md).
