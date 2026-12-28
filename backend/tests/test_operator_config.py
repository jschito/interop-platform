"""Who runs an instance is configuration, not code.

The imprint, the privacy policy and the terms of use speak for an operator. The
software is published, so a copy of it must never speak for the people who wrote
it: without OPERATOR_* settings there is no operator, no terms are put to anyone,
outgoing requests carry no contact address — and outside development the service
refuses to start, because an instance other people use needs an imprint.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from app.config import Settings

ROOT = Path(__file__).resolve().parents[2]

OPERATOR = dict(
    operator_name='Kursanbieter AG', operator_legal_form='Aktiengesellschaft',
    operator_owner='', operator_register_no='CHE-000.000.000',
    operator_place='Bern, Schweiz', operator_place_en='Bern, Switzerland',
    operator_email='kurse@example.org',
)


def _settings(**fields) -> Settings:
    base = dict(jwt_secret='s' * 40, ip_hash_salt='salt', mcp_service_key='',
                environment='production', public_base_url='https://kurse.example.org')
    return Settings.model_construct(**{**base, **fields})


def test_nothing_is_assumed_about_the_operator():
    nobody = _settings()
    assert nobody.operator_configured is False
    assert nobody.operator is None


def test_name_place_and_email_make_an_operator():
    for missing in ('operator_name', 'operator_place', 'operator_email'):
        assert _settings(**{**OPERATOR, missing: '  '}).operator_configured is False
    settings = _settings(**OPERATOR)
    assert settings.operator == {
        'name': 'Kursanbieter AG',
        'legal_form_de': 'Aktiengesellschaft',
        # No English form given: the German one stands in.
        'legal_form_en': 'Aktiengesellschaft',
        'owner': '',
        'register_no': 'CHE-000.000.000',
        'place_de': 'Bern, Schweiz',
        'place_en': 'Bern, Switzerland',
        'email': 'kurse@example.org',
    }


def test_outgoing_requests_carry_the_operators_contact_and_nobody_elses():
    assert _settings(**OPERATOR).outbound_user_agent == (
        'kurse.example.org course platform '
        '(GIS interoperability teaching; contact kurse@example.org)'
    )
    anonymous = _settings().outbound_user_agent
    assert 'operator not configured' in anonymous
    assert '@' not in anonymous and 'example.org' not in anonymous


def test_a_public_instance_refuses_to_start_without_an_operator():
    with pytest.raises(RuntimeError, match='OPERATOR_NAME'):
        _settings().validate_security()
    _settings(**OPERATOR).validate_security()


def test_a_development_copy_starts_without_one():
    _settings(environment='dev').validate_security()


# What identifies the operator of the original instance. None of it may be written
# into the code that every copy runs.
OPERATOR_OF_THE_ORIGINAL = ('CHE-479', 'Joram Schito')
# The software's own copyright line is not an operator detail.
COMPANY = 'Joram Schito'
CODE_DIRS = ('backend/app', 'frontend/src', 'mcp-geo-kurs/geo_kurs', 'deploy', 'db')
# Where the authors may be named: as the copyright holders of the software.
ALLOWED = {
    'frontend/src/i18n/de.ts': (COMPANY,),
    'frontend/src/i18n/en.ts': (COMPANY,),
}
SUFFIXES = {'.py', '.ts', '.tsx', '.yml', '.yaml', '.sh', '.ps1', '.sql', '.example', '.conf', '.html'}


def _code_files():
    for top in CODE_DIRS:
        for folder, dirs, files in os.walk(ROOT / top):
            dirs[:] = [d for d in dirs if d not in {'node_modules', '__pycache__', 'dist'}]
            for name in files:
                path = Path(folder) / name
                if path.suffix in SUFFIXES:
                    yield path.relative_to(ROOT).as_posix(), path


def test_the_operator_of_the_original_instance_is_not_written_into_the_code():
    hits = []
    for rel, path in _code_files():
        text = path.read_text(encoding='utf-8', errors='ignore')
        for needle in (*OPERATOR_OF_THE_ORIGINAL, COMPANY):
            if needle in text and needle not in ALLOWED.get(rel, ()):
                hits.append(f'{rel}: {needle}')
    assert not hits, hits
