"""Runs a UMLT mapping through the platform's tool chain locally — no Docker, no database.

    ILI_TOOLS_DIR=<folder with ili2c-*/, ili2gpkg-*/, ilivalidator-*/> \\
    backend/.venv/Scripts/python scripts/run_umlt_local.py \\
        --source-model shared_data/Police_Buildings.ili --target-model shared_data/Zone_Plan.ili \\
        --data shared_data/exercise_data/Police_Buildings_Data.xml \\
        --mapping shared_data/umlt/solutions/Police_Buildings_to_Zone_Plan.ilit [--srs 2056] [--out DIR]

The same steps and flags as the two job kinds umlt_setup and umlt_transform
(backend/app/services/umlt_jobs.py, tools.py): ili2c -oIMD16 per model, ili2gpkg
--schemaimport/--import for the source store, --schemaimport for the target store,
the engine CLI, ili2gpkg --export, ilivalidator. Each model is compiled from a
directory of its own, in front of shared_data/ — exactly as on the platform.

It is the quickest way to try a mapping against real data before it becomes an
example. Prints the object counts, the engine's problems and the validator's verdict;
everything it wrote stays in --out (default: a temp directory it names).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding='utf-8', errors='replace')  # tool output is not always cp1252
MATERIAL = ROOT / 'shared_data'
sys.path.insert(0, str(ROOT / 'backend'))

from app.services.umlt import model as umlt_model  # noqa: E402


def _jar(tools: Path, prefix: str) -> Path:
    found = sorted(tools.glob(f'{prefix}-*/{prefix}*.jar'))
    if not found:
        sys.exit(f'No {prefix} jar below {tools}')
    return found[-1]


def _run(cmd: list[str], what: str, *, check: bool = True) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if check and result.returncode != 0:
        sys.exit(f'{what} failed ({result.returncode}):\n{result.stdout[-3000:]}\n{result.stderr[-3000:]}')
    return result


def _model_name(ili: Path) -> str:
    match = re.search(r'^\s*MODEL\s+([A-Za-z_][A-Za-z0-9_]*)', ili.read_text(encoding='utf-8', errors='replace'),
                      re.M)
    if not match:
        sys.exit(f'No MODEL in {ili}')
    return match.group(1)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--source-model', type=Path, required=True)
    parser.add_argument('--target-model', type=Path, required=True)
    parser.add_argument('--data', type=Path, required=True)
    parser.add_argument('--mapping', type=Path, required=True)
    parser.add_argument('--srs', type=int, default=2056)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()

    tools = Path(os.environ.get('ILI_TOOLS_DIR', ''))
    if not tools.is_dir():
        sys.exit('Set ILI_TOOLS_DIR to the folder holding ili2c-<v>/, ili2gpkg-<v>/ and ilivalidator-<v>/')
    ili2c, ili2gpkg, validator = (_jar(tools, p) for p in ('ili2c', 'ili2gpkg', 'ilivalidator'))
    out = args.out or Path(tempfile.mkdtemp(prefix='umlt-local-'))
    out.mkdir(parents=True, exist_ok=True)

    names, imds, dirs = {}, {}, {}
    for side, ili in (('source', args.source_model), ('target', args.target_model)):
        dirs[side] = out / 'models' / side
        if dirs[side].exists():
            shutil.rmtree(dirs[side])
        dirs[side].mkdir(parents=True)
        shutil.copyfile(ili, dirs[side] / 'model.ili')
        names[side] = _model_name(ili)
        imds[side] = out / f'{side}.imd'
        modeldir = f'{dirs[side]};{MATERIAL};http://models.interlis.ch/'
        _run(['java', '-jar', str(ili2c), '-oIMD16', '--out', str(imds[side]), '--modeldir', modeldir,
              str(dirs[side] / 'model.ili')], f'ili2c ({side})')

    def gpkg(side: str, *extra: str) -> list[str]:
        return ['java', '-jar', str(ili2gpkg), '--dbfile', str(out / f'{side}.gpkg'),
                '--modeldir', f'{dirs[side]};{MATERIAL};http://models.interlis.ch/', *extra]

    layout = ['--strokeArcs', '--createTidCol', '--createMetaInfo', '--sqlEnableNull',
              '--defaultSrsAuth', 'EPSG', '--defaultSrsCode', str(args.srs)]
    for side in ('source', 'target'):
        (out / f'{side}.gpkg').unlink(missing_ok=True)
        # as tools.ili2gpkg_schemaimport_command: baskets on the source side only
        baskets = ['--createBasketCol'] if side == 'source' else []
        _run(gpkg(side, '--schemaimport', *layout, *baskets, '--models', names[side]),
             f'ili2gpkg schemaimport ({side})')
    _run(gpkg('source', '--import', '--strokeArcs', '--importTid', '--disableValidation', '--skipReferenceErrors',
              '--models', names['source'], str(args.data)), 'ili2gpkg import')

    models = {'source': umlt_model.describe_model(imds['source']),
              'target': umlt_model.describe_model(imds['target'])}
    (out / 'models.json').write_text(json.dumps(models), encoding='utf-8')
    engine = _run([sys.executable, str(ROOT / 'backend' / 'app' / 'services' / 'umlt' / 'cli.py'),
                   '--models', str(out / 'models.json'), '--mapping', str(args.mapping),
                   '--source', str(out / 'source.gpkg'), '--target', str(out / 'target.gpkg'),
                   '--report', str(out / 'engine-report.json')], 'engine', check=False)
    print(engine.stdout.strip())
    if engine.returncode != 0:
        sys.exit(f'engine exit {engine.returncode}\n{engine.stderr[-3000:]}')

    target_xtf = out / 'target.xtf'
    _run(gpkg('target', '--export', '--strokeArcs', '--exportTid', '--disableValidation',
              '--models', names['target'], str(target_xtf)), 'ili2gpkg export')
    log = out / 'validation.log'
    verdict = _run(['java', '-jar', str(validator), '--modeldir',
                    f'{dirs["target"]};{MATERIAL};http://models.interlis.ch/', '--log', str(log),
                    str(target_xtf)], 'ilivalidator', check=False)
    lines = (verdict.stdout + verdict.stderr).splitlines()
    for line in lines:
        if line.startswith('Error') or 'objects in CLASS' in line:
            print(line[:240])
    print('VALID' if verdict.returncode == 0 else f'NOT VALID ({sum(l.startswith("Error") for l in lines)} errors)')
    print(f'output: {out}')


if __name__ == '__main__':
    main()
