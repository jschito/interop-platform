"""Regenerates backend/tests/fixtures/umlt/ from the real tools.

    ILI_TOOLS_DIR=<folder with ili2c-*/ and ili2gpkg-*/> python scripts/make_umlt_test_fixtures.py

The UMLT tests run without Java: they work on what ili2c and ili2gpkg produced,
captured here once. Captured, not hand-written, for the reason given in
docs/ARCHITECTURE.md §9 — a fixture someone typed tests what they believed the
tool writes; one the tool wrote tests what it writes.

  <Model>.imd          `ili2c -oIMD16` — the compiled model
  <name>_source.sql    the working store after `ili2gpkg --schemaimport` + `--import`
  <name>_target.sql    the empty working store after `ili2gpkg --schemaimport`

The stores are kept as SQL text so a diff of a tool upgrade is readable; the
tests rebuild the GeoPackage from it. Run this again after bumping ILI2C_VERSION
or ILI2GPKG_VERSION in backend/Dockerfile.worker, and read the diff.
"""

from __future__ import annotations

import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MATERIAL = ROOT / 'shared_data'
OUT = ROOT / 'backend' / 'tests' / 'fixtures' / 'umlt'

# Police_Buildings is tested on a small synthetic dataset written by
# scripts/make_transform_example_data.py, not on the 3928 objects of the course
# file: the tests need its edge cases (a hole, a shared wall, a second status
# value) and should stay fast.
PB_TEST_DATA = OUT / 'Police_Buildings_test.xtf'

CASES = {
    'camp': ('Camp_Register', 'Tourism_Map', MATERIAL / 'exercise_data/Camp_Register.xtf'),
    'pb': ('Police_Buildings', 'Police_Buildings_Target', PB_TEST_DATA),
    'f3': ('Police_Buildings', 'Zone_Plan', PB_TEST_DATA),
    'ilitown': ('Ilitown', 'Citymap', MATERIAL / 'exercise_data/Ilitown.xtf'),
    # Compiled models only (no working stores): enough to check the shipped
    # solutions; executing them on the real data is scripts/run_umlt_local.py.
    'f4': ('Simplified_GINA_Model', 'Target_Model', None),
    'a8': ('Beispiel_GINA_Model', 'Fallbeispiel', None),
    'o4': ('Ilitown', 'CantonMap', None),
    'm7': ('KGS_PBC_V2_2', 'Cultural_Heritage_Points', None),
    'isos': ('ISOS_V2', 'Cultural_Heritage_Points', None),
    # The constructs of ISOS_V2 in small (inheritance across topics, BAGs of
    # structures, multilingual texts), with data the tests can run on.
    'sites': ('Sites_Test', 'Cultural_Heritage_Points', OUT / 'Sites_Test.xtf'),
}


def _jar(tools: Path, prefix: str) -> Path:
    matches = sorted(tools.glob(f'{prefix}-*/{prefix}*.jar'))
    if not matches:
        sys.exit(f'No {prefix} jar below {tools}')
    return matches[-1]


def _java(jar: Path, *args: object) -> None:
    result = subprocess.run(['java', '-jar', str(jar), *map(str, args)],
                            capture_output=True, text=True)
    if result.returncode != 0:
        sys.exit(f'{jar.name} failed:\n{result.stdout}\n{result.stderr}')


def _dump(gpkg: Path, target: Path) -> None:
    db = sqlite3.connect(gpkg)
    lines = [line for line in db.iterdump()
             # The R-tree shadow tables cannot be recreated by plain SQL and are
             # not used: the schema is created without a spatial index.
             if 'rtree_' not in line]
    db.close()
    # ili2db records the model directories it was run with — a path on whoever's
    # machine generated the fixture. It has no bearing on the tests.
    setting = re.compile(r"(VALUES\('ch\.interlis\.ili2c\.ilidirs',')[^']*'")
    lines = [setting.sub(lambda m: m.group(1) + ".'", line) for line in lines]
    target.write_text('\n'.join(lines) + '\n', encoding='utf-8', newline='\n')


def main() -> None:
    tools = Path(os.environ.get('ILI_TOOLS_DIR', ''))
    if not tools.is_dir():
        sys.exit('Set ILI_TOOLS_DIR to the folder holding ili2c-<v>/ and ili2gpkg-<v>/')
    ili2c, ili2gpkg = _jar(tools, 'ili2c'), _jar(tools, 'ili2gpkg')
    OUT.mkdir(parents=True, exist_ok=True)
    # The repository is needed for models that import standard ones (KGS: CHAdminCodes_V1 …).
    modeldir = f'{MATERIAL};{OUT};http://models.interlis.ch/'

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for name, (source, target, data) in CASES.items():
            for model in (source, target):
                ili = MATERIAL / f'{model}.ili'
                if not ili.is_file():
                    ili = OUT / f'{model}.ili'
                _java(ili2c, '-oIMD16', '--out', OUT / f'{model}.imd', '--modeldir', modeldir, ili)
            if data is None:
                print(f'{name}: {source} -> {target} (models only)')
                continue
            for side, model in (('source', source), ('target', target)):
                gpkg = work / f'{name}_{side}.gpkg'
                # as tools.ili2gpkg_schemaimport_command: baskets on the source side only
                _java(ili2gpkg, '--schemaimport', '--dbfile', gpkg, '--modeldir', modeldir,
                      '--strokeArcs', '--createTidCol', '--createMetaInfo', '--sqlEnableNull',
                      *(['--createBasketCol'] if side == 'source' else []),
                      '--defaultSrsCode', 2056, '--models', model)
                if side == 'source':
                    _java(ili2gpkg, '--import', '--dbfile', gpkg, '--modeldir', modeldir,
                          '--strokeArcs', '--importTid', '--disableValidation',
                          '--models', model, data)
                _dump(gpkg, OUT / f'{name}_{side}.sql')
            print(f'{name}: {source} -> {target}')
        shutil.rmtree(work, ignore_errors=True)


if __name__ == '__main__':
    main()
