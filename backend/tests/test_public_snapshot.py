"""The public repository is a snapshot made with `git archive`, which leaves out
every file marked `export-ignore` in .gitattributes — the maintainer's working
notes. A link to such a file from anything that *is* published would be dead on
the day of publication, so no published text file may name one. And what is
published describes the software, not the server it was first installed on.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEXT_SUFFIXES = {'.md', '.py', '.ts', '.tsx', '.yml', '.yaml', '.json', '.ps1', '.sh', '.cff', '.conf', '.sql'}
SKIP_DIRS = {'.git', 'node_modules', 'dist', '.venv', '__pycache__', '.pytest_cache'}


def _export_ignored() -> list[str]:
    lines = (ROOT / '.gitattributes').read_text(encoding='utf-8').splitlines()
    return [line.split()[0] for line in lines
            if line.strip() and not line.startswith('#') and 'export-ignore' in line.split()[1:]]


def _published_text_files(ignored: set[str]):
    for folder, dirs, files in os.walk(ROOT):
        # Pruned in place, so node_modules and the like are never descended into.
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            path = Path(folder) / name
            rel = path.relative_to(ROOT)
            if path.suffix not in TEXT_SUFFIXES or rel.as_posix() in ignored:
                continue
            if rel.as_posix() == 'backend/tests/test_public_snapshot.py':
                continue
            yield rel, path


def test_the_working_notes_are_left_out_of_the_snapshot():
    ignored = _export_ignored()
    assert 'docs/HANDOFF.md' in ignored
    assert 'docs/PLAN_NEXT_SESSION.md' in ignored
    assert 'docs/WISHLIST.md' in ignored


# The software is published for anybody to run. What it says about the installation
# it was written for stops at the public address of that course instance; how that
# server is built is nobody's business and no help to anyone who runs their own.
INSTALLATION_DETAILS = re.compile(
    r'\bDMZ\b|supernas|ikgpgis|bookstack|home ?lab|private (infrastructure )?(runbook|documentation)'
    r'|hardening doc|\b(?!(?:10\.0\.0\.0/8|172\.16\.0\.0/12|192\.168\.0\.0/16)\b)(?:10\.\d{1,3}|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b',
    re.IGNORECASE,
)
# Addresses that are test data: the proxy's own tests refuse exactly these.
PRIVATE_ADDRESS_FIXTURES = {'backend/tests/test_ogc_proxy.py'}

# The public host name of the original course instance. It may stand where the
# instance is pointed to, and where it is part of an identifier (the namespace of
# the course's knowledge graph and of the transformation service) — and nowhere as
# a default or an example, where a copy would silently take it over.
ORIGINAL_HOST = 'interop.shackdata.com'
ORIGINAL_HOST_ALLOWED = {
    'README.md', 'CITATION.cff', 'SECURITY.md',                 # points to the instance
    'backend/app/sparql_guard.py', 'backend/tests/test_sparql_graph_guard.py',
    'deploy/kg/ontology.ttl', 'deploy/kg/mapping.obda', 'deploy/kg/facts.ttl',
    'frontend/src/pages/linked-data-page.tsx',                  # namespace of the graph
    'backend/app/services/umlt/wfs.py', 'backend/app/services/umlt/xmi.py',
    'scripts/make_transform_example_data.py',                   # namespace, sender of the demo data
}
WIDER_SUFFIXES = TEXT_SUFFIXES | {'.ttl', '.obda', '.mjs', '.html', '.example', '.template', '.bat', '.txt'}


def _published_files(ignored: set[str]):
    for folder, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and d != '.localdata']
        for name in files:
            path = Path(folder) / name
            rel = path.relative_to(ROOT).as_posix()
            if rel in ignored or rel == 'backend/tests/test_public_snapshot.py':
                continue
            if path.suffix in WIDER_SUFFIXES or name in {'Caddyfile', 'Dockerfile', '.gitattributes'}:
                yield rel, path


def test_nothing_published_describes_the_original_installation():
    ignored = set(_export_ignored())
    hits = []
    for rel, path in _published_files(ignored):
        if rel.startswith('shared_data/') or rel == 'frontend/package-lock.json':
            continue
        text = path.read_text(encoding='utf-8', errors='ignore')
        for number, line in enumerate(text.splitlines(), 1):
            found = INSTALLATION_DETAILS.search(line)
            if found and rel not in PRIVATE_ADDRESS_FIXTURES:
                hits.append(f'{rel}:{number}: {found.group(0)}')
            if ORIGINAL_HOST in line and rel not in ORIGINAL_HOST_ALLOWED:
                hits.append(f'{rel}:{number}: {ORIGINAL_HOST}')
    assert not hits, hits


def test_nothing_published_names_a_file_that_is_left_out():
    ignored = _export_ignored()
    names = {Path(p).name for p in ignored}
    hits = []
    for rel, path in _published_text_files(set(ignored)):
        text = path.read_text(encoding='utf-8', errors='ignore')
        hits += [f'{rel.as_posix()} names {name}' for name in names if name in text]
    assert not hits, hits
