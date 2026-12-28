# Contributing

Thank you for wanting to improve the platform. It is a teaching tool, maintained by one
person next to teaching; small, focused contributions are the ones that get merged
quickly.

## What helps most

- **Corrections** — a wrong explanation, a misleading error message, a flag described
  badly. On a learning platform these are bugs.
- **Validation hints** — a message of `ilivalidator` that deserves an explanation for
  beginners, with the exact wording of the message.
- **Translations** — the interface exists in German and English. French and Italian
  would open it to the whole of Switzerland; see *Languages* below.
- **Exercises and examples** — a pair of models with a dataset and a mapping, with data
  you are allowed to publish.
- **Code** — fixes, and features that serve teaching. For anything larger than a fix,
  open an issue first and describe what a learner gains; it saves both sides work.

Security problems do not belong in an issue — see [`SECURITY.md`](SECURITY.md).

## Setting up

The README describes how to start the stack locally (*Run it yourself*). For most work
the tests are enough and need neither Docker nor a database:

```bash
cd backend
python -m venv .venv && . .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python -m pytest

cd ../frontend
npm ci
npx tsc -b && npx eslint . && npm run build
```

A pull request should leave all four green: `pytest`, `tsc`, `eslint`, `build`.

## Conventions that matter here

- **A command is an argument list, never a shell string.** Everything a user can
  influence is validated before it reaches a tool, and no value may begin with `-`.
- **The database is the boundary.** What a participant may touch is decided by
  PostgreSQL grants on their seat role, not by checks in application code.
- **Tool versions are pinned** in `backend/Dockerfile.worker`, and the hint texts and the
  local commands are calibrated against them. Bump a version deliberately, in a change
  of its own, with the tests that depend on it.
- **Migrations are forward-only.** Never edit an applied file in `db/migrations/`; add
  the next number.
- **Tests are pure.** They run without a database and without the tools, on fixtures. A
  new behaviour comes with a test that fails without it.
- **Comments say why.** The code is read by students; a comment explains the reason for
  a decision, not what the next line does.
- **No secrets, no addresses.** The repository contains no IP addresses, no network
  topology and no credentials — not in code, not in documentation, not in test data.

## Languages

All interface text lives in `frontend/src/i18n/`. German is the source: `de.ts` and the
`*.de.ts` files define the types, the English files implement them, so a missing key is a
compile error. German follows Swiss spelling (no «ß», guillemets for quotation marks).

The terms of use and the privacy policy are legal texts of the operator; the German
version is authoritative. Please do not change them in a pull request.

To add a language, add the catalogue files next to the English ones and the language to
`frontend/src/i18n/index.ts` — and say so in an issue first, so the work is not done
twice.

## Data and models

Models, datasets and mappings live in
[`interop-data`](https://github.com/jschito/interop-data), which is the submodule
`shared_data/` here; send the pull request there. Only contribute data you may publish, and
say where it comes from: add a line to its README with the owner and the terms. Synthetic
data is welcome and is the simplest case. Personal data never belongs in the repository.

## Acknowledging others

If your contribution implements a published method, uses somebody's specification or
brings a tool into the stack, name them: in the code where it is used, in
[`ACKNOWLEDGEMENTS.md`](ACKNOWLEDGEMENTS.md) and in `frontend/src/i18n/credits.*.ts`, and
with its licence in [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

## Licence of contributions

The project is under the MIT licence. By opening a pull request you confirm that the
contribution is your own work, or that you have the right to submit it, and that it may
be distributed under the same licence.

## Conduct

Be kind, be precise, assume good faith. Many people here are learning — that is what the
platform is for.
