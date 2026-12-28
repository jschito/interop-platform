"""Shared set-up for the UMLT tests.

Everything here works on fixtures captured from the real tools (see
scripts/make_umlt_test_fixtures.py): the IlisMeta16 files ili2c wrote and the
working stores ili2gpkg created. No Java, no database.
"""

from __future__ import annotations

import sqlite3
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.services.umlt import check, engine, model, store, syntax

FIXTURES = Path(__file__).parent / 'fixtures' / 'umlt'
MATERIAL = Path(__file__).resolve().parents[2] / 'shared_data'

CASES = {
    'camp': ('Camp_Register', 'Tourism_Map'),
    'pb': ('Police_Buildings', 'Police_Buildings_Target'),
    'f3': ('Police_Buildings', 'Zone_Plan'),
    'f4': ('Simplified_GINA_Model', 'Target_Model'),
    'a8': ('Beispiel_GINA_Model', 'Fallbeispiel'),
    'o4': ('Ilitown', 'CantonMap'),
    'm7': ('KGS_PBC_V2_2', 'Cultural_Heritage_Points'),
    'isos': ('ISOS_V2', 'Cultural_Heritage_Points'),
    'sites': ('Sites_Test', 'Cultural_Heritage_Points'),
    'ilitown': ('Ilitown', 'Citymap'),
}

DEMO = MATERIAL / 'umlt' / 'Camp_Register_to_Tourism_Map.ilit'
SOLUTION_E2 = MATERIAL / 'umlt' / 'solutions' / 'Police_Buildings_to_Target.ilit'
SOLUTION_F3 = MATERIAL / 'umlt' / 'solutions' / 'Police_Buildings_to_Zone_Plan.ilit'
SOLUTIONS = MATERIAL / 'umlt' / 'solutions'
SOLUTION_Y3 = SOLUTIONS / 'Ilitown_to_Citymap.ilit'
SOLUTION_F4 = SOLUTIONS / 'Simplified_GINA_Model_to_Target_Model.ilit'
SOLUTION_A8 = SOLUTIONS / 'Beispiel_GINA_Model_to_Fallbeispiel.ilit'
SOLUTION_O4 = SOLUTIONS / 'Ilitown_to_CantonMap.ilit'
SOLUTION_M7 = SOLUTIONS / 'KGS_to_Cultural_Heritage_Points.ilit'
SOLUTION_M7_ISOS = SOLUTIONS / 'ISOS_to_Cultural_Heritage_Points.ilit'


@lru_cache(maxsize=None)
def describe(model_name: str) -> dict[str, Any]:
    return model.describe_model(FIXTURES / f'{model_name}.imd')


def models(case: str) -> tuple[dict[str, Any], dict[str, Any]]:
    source, target = CASES[case]
    return describe(source), describe(target)


def build_store(tmp_path: Path, name: str) -> Path:
    """Rebuild a working store from its SQL fixture."""
    tmp_path.mkdir(parents=True, exist_ok=True)
    path = tmp_path / f'{name}.gpkg'
    db = sqlite3.connect(path)
    db.executescript((FIXTURES / f'{name}.sql').read_text(encoding='utf-8'))
    db.commit()
    db.close()
    return path


def analyze(case: str, text: str) -> check.Plan:
    source, target = models(case)
    return check.analyze(syntax.parse(text), source, target)


def codes(plan: check.Plan, severity: str | None = None) -> list[str]:
    return [d.code for d in plan.diagnostics if severity is None or d.severity == severity]


def run(tmp_path: Path, case: str, text: str) -> tuple[dict[str, Any], store.Store]:
    """Execute a mapping and hand back the report and the (reopened) target store."""
    source_model, target_model = models(case)
    plan = check.analyze(syntax.parse(text), source_model, target_model)
    assert plan.ok, [d.message for d in plan.diagnostics if d.severity == 'error']
    source = store.Store(build_store(tmp_path, f'{case}_source'), source_model)
    target_path = build_store(tmp_path, f'{case}_target')
    target = store.Store(target_path, target_model, writable=True)
    report = engine.execute(plan, source, target)
    source.close()
    target.close()
    return report, store.Store(target_path, target_model)


def wrap(case: str, body: str) -> str:
    """A complete mapping model around the pins and actions of a test."""
    source, target = CASES[case]
    return (
        f'MAPPING MODEL T =\n  IMPORTS UNQUALIFIED UMLT;\n  IMPORTS {source}, {target};\n'
        f'  TOPIC T =\n    ACTIVITY A =\n      TRANSFORMATION Tr =\n{body}\n'
        '      END Tr;\n    END A;\n  END T;\nEND T.\n'
    )
