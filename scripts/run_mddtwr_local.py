"""Runs the full MDDTWR chain locally: original dataset -> XTF -> UMLT -> XTF -> OGR format.

    ILI_TOOLS_DIR=<folder with ili2c-*/, ili2gpkg-*/, ilivalidator-*/> OGR2OGR=<path to ogr2ogr> \\
    backend/.venv/Scripts/python scripts/run_mddtwr_local.py \\
        --data <shapefile|gpkg|geojson|zip> --source-model <.ili> [--rules <file>] \\
        [--target-model <.ili> --mapping <.ilit> --format GeoJSON] [--out DIR]

Without --target-model only the reading end runs (element D, as in Exercise F.2).
The code under test is the platform's own: services/mddtwr_jobs.py (unpack, load)
and the command builders of services/tools.py; the middle is scripts/run_umlt_local.py.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'backend'))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

from app.services import mddtwr_jobs, tools  # noqa: E402
from app.services.umlt import model as umlt_model  # noqa: E402
from app.services.umlt import store as umlt_store  # noqa: E402

MATERIAL = ROOT / 'shared_data'


def _jar(tools_dir: Path, prefix: str) -> str:
    found = sorted(tools_dir.glob(f'{prefix}-*/{prefix}*.jar'))
    if not found:
        sys.exit(f'No {prefix} jar below {tools_dir}')
    return str(found[-1])


def _run(cmd: list[str], what: str) -> subprocess.CompletedProcess[str]:
    if os.environ.get('OGR_NO_IF') == '1' and '-if' in cmd:
        # Local GDAL older than the server's (no -if): drop the allowlist for the
        # local run only. The server always applies it.
        cmd = [c for i, c in enumerate(cmd) if c != '-if' and (i == 0 or cmd[i - 1] != '-if')]
    result = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if result.returncode != 0:
        sys.exit(f'{what} failed ({result.returncode}):\n{result.stdout[-3000:]}\n{result.stderr[-3000:]}')
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--data', type=Path, required=True)
    parser.add_argument('--source-model', type=Path, required=True)
    parser.add_argument('--rules', type=Path)
    parser.add_argument('--target-model', type=Path)
    parser.add_argument('--mapping', type=Path)
    parser.add_argument('--format', default='GeoJSON')
    parser.add_argument('--srs', type=int, default=2056)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()

    tools_dir = Path(os.environ.get('ILI_TOOLS_DIR', ''))
    if not tools_dir.is_dir():
        sys.exit('Set ILI_TOOLS_DIR')
    settings = SimpleNamespace(
        java_bin='java', ili2c_jar=_jar(tools_dir, 'ili2c'), ili2gpkg_jar=_jar(tools_dir, 'ili2gpkg'),
        ilivalidator_jar=_jar(tools_dir, 'ilivalidator'), ili2gpkg_heap_mb=1024, ilivalidator_heap_mb=1024,
        ogr2ogr_bin=os.environ.get('OGR2OGR', 'ogr2ogr'), course_material_dir=str(MATERIAL),
    )
    out = args.out or Path(tempfile.mkdtemp(prefix='mddtwr-local-'))
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    # ---- element D, reading
    dataset = mddtwr_jobs.unpack(args.data, out / 'input')
    model_dir = out / 'models' / 'source'
    model_dir.mkdir(parents=True)
    shutil.copyfile(args.source_model, model_dir / 'model.ili')
    imd = out / 'source.imd'
    _run(tools.ili2c_output_command(settings, model_path=model_dir / 'model.ili', out=imd, kind='IMD16',
                                    model_dir=model_dir), 'ili2c')
    model = umlt_model.describe_model(imd)
    staging = out / mddtwr_jobs.STAGING
    _run(tools.ogr2ogr_stage_command(settings, source=dataset, output_path=staging), 'ogr2ogr (stage)')
    store_path = out / mddtwr_jobs.STORE
    _run(tools.ili2gpkg_schemaimport_command(settings, dbfile=store_path, model=model['name'],
                                             model_dir=model_dir, srs_code=args.srs), 'ili2gpkg schemaimport')
    store = umlt_store.Store(store_path, model, writable=True)
    try:
        report = mddtwr_jobs.load(staging, store, model,
                                  args.rules.read_text(encoding='utf-8') if args.rules else '')
    finally:
        store.close()
    for layer in report['layers']:
        print(f'[load] {layer["layer"]} -> {layer["class"]}: {layer["written"]} of {layer["read"]}')
        print(f'         fields: {", ".join(layer["fields"])}')
        print(f'         ignored: {len(layer["ignored"])}   unfilled: {", ".join(layer["unfilled"]) or "-"}')
        for p in layer['problems']:
            print(f'         problem x{p["count"]}: {p["message"]}')
    for error in report['rule_errors']:
        print(f'[rules] {error}')
    transfer = out / 'source.xtf'
    _run(tools.ili2gpkg_export_command(settings, dbfile=store_path, model=model['name'], model_dir=model_dir,
                                       output=transfer), 'ili2gpkg export')
    check = subprocess.run(tools.ilivalidator_model_dir_command(
        settings, source=transfer, log_path=out / 'validation.log', model_dir=model_dir),
        capture_output=True, text=True, encoding='utf-8', errors='replace')
    errors = [l for l in (check.stdout + check.stderr).splitlines() if l.startswith('Error')]
    print('[D in] source.xtf', 'VALID' if check.returncode == 0 else f'NOT VALID: {errors[:5]}')
    if not args.target_model:
        print(f'output: {out}')
        return

    # ---- element E, the semantic transformation (the platform's chain, locally)
    umlt_out = out / 'umlt'
    result = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'run_umlt_local.py'),
                             '--source-model', str(args.source_model), '--target-model', str(args.target_model),
                             '--data', str(transfer), '--mapping', str(args.mapping), '--srs', str(args.srs),
                             '--out', str(umlt_out)], capture_output=True, text=True, encoding='utf-8',
                            errors='replace')
    print(result.stdout.strip())
    if result.returncode != 0:
        sys.exit(result.stderr[-3000:])

    # ---- element D, writing
    target_imd = umlt_out / 'target.imd'
    target_model = umlt_model.describe_model(target_imd)
    store = umlt_store.Store(umlt_out / 'target.gpkg', target_model)
    try:
        layers = [(c['name'], *store.layout(c['qname'])) for c in target_model['classes']
                  if c['kind'] == 'class' and store.has_class(c['qname']) and store.count(c['qname'])]
    finally:
        store.close()
    export_dir = out / 'export'
    export_dir.mkdir()
    ext = tools.OGR_OUTPUT_FORMATS[args.format]['ext']
    for index, (name, table, columns) in enumerate(layers):
        if args.format in tools.DIRECTORY_FORMATS:
            destination = export_dir
        elif args.format == 'GPKG':
            destination = export_dir / f'{target_model["name"]}{ext}'
        else:
            destination = export_dir / f'{name}{ext}'
        _run(tools.ogr2ogr_export_layer_command(
            settings, source=umlt_out / 'target.gpkg', table=table, layer_name=name,
            columns=[(sql, attr) for sql, attr, _ in columns],
            output_format=args.format, output_path=destination,
            update=(args.format == 'GPKG' or args.format in tools.DIRECTORY_FORMATS) and index > 0,
        ), f'ogr2ogr export {name}')
    print('[D out]', ', '.join(sorted(p.name for p in export_dir.iterdir())))
    print(f'output: {out}')


if __name__ == '__main__':
    main()
