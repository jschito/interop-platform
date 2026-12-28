"""The UMLT engine as a command.

    python app/services/umlt/cli.py --models models.json --mapping mapping.ilit \\
        --source source.gpkg --target target.gpkg --report engine-report.json

The worker starts the engine through this entry point rather than calling it
in-process, so that a transformation is a tool run like ili2db or ilivalidator:
it can be killed when it exceeds its time, it does not share memory with the
worker, and what it prints becomes the job log a participant reads.

Exit codes: 0 executed · 2 the mapping has errors and was not executed ·
1 anything else. An executed transformation exits 0 even if the data it wrote
are invalid — judging that is the validator's step, not this one's.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

if __package__ in (None, ''):
    # Started by path (the worker does, from a job directory): make the
    # application importable from where this file lies, not from where we are.
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from app.services.umlt import check, engine, store, syntax  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog='umlt', description=__doc__.split('\n\n')[0])
    for name in ('models', 'mapping', 'source', 'target', 'report'):
        parser.add_argument(f'--{name}', required=True, type=Path)
    args = parser.parse_args(argv)

    started = time.monotonic()
    models = json.loads(args.models.read_text(encoding='utf-8'))
    source_model, target_model = models['source'], models['target']
    print(f'UMLT: {source_model["name"]} -> {target_model["name"]}')

    try:
        mapping = syntax.parse(args.mapping.read_text(encoding='utf-8'))
    except syntax.UmltSyntaxError as exc:
        print(f'Error: line {exc.line}: {exc.message}')
        return 2

    plan = check.analyze(mapping, source_model, target_model)
    for diagnostic in plan.diagnostics:
        if diagnostic.severity == 'info':
            continue
        where = ' '.join(p for p in (diagnostic.action, diagnostic.target) if p)
        print(f'{diagnostic.severity.capitalize()}: {where + ": " if where else ""}{diagnostic.message}')
    if not plan.ok:
        print('...the mapping has errors and is not executed')
        return 2

    source = target = None
    try:
        source = store.Store(args.source, source_model)
        target = store.Store(args.target, target_model, writable=True)
        report = engine.execute(plan, source, target)
    except (engine.TransformationError, store.StoreError) as exc:
        print(f'Error: {exc}')
        return 1
    finally:
        for opened in (source, target):
            if opened is not None:
                opened.close()

    for action in report['actions']:
        made = ', '.join(f'{n} {name}' for name, n in action['created'].items()) or 'nothing'
        dropped = f' ({action["dropped"]} without a partner, dropped)' if action['dropped'] else ''
        print(f'  TRAFO_ACTION {action["name"]}: {action["runs"]} runs over '
              f'{action["driving"]} -> {made}{dropped}')
    for link in report['links']:
        print(f'  ASSOCIATION {link["association"]}: {link["count"]} links ({link["how"]})')
    for problem in report['problems']:
        where = ' '.join(p for p in (problem['action'], problem['target']) if p)
        examples = f' — e.g. object {", ".join(problem["examples"])}' if problem['examples'] else ''
        print(f'  Problem ({problem["count"]}x) {where}: {problem["message"]}{examples}')

    totals = report['totals']
    print(f'...{totals["source_objects"]} source objects read, '
          f'{totals["source_objects_unused"]} not transferred, '
          f'{totals["target_objects"]} target objects written '
          f'in {time.monotonic() - started:.1f}s')

    report['coverage'] = plan.coverage
    report['diagnostics'] = [d.as_dict() for d in plan.diagnostics]
    args.report.write_text(json.dumps(report, ensure_ascii=False, default=str), encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main())
