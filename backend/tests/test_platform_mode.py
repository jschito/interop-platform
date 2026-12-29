"""The local mode has no sign-in, so it must never run where anybody else can reach it."""

import pytest

from app.config import Settings
from app.security import terms_accepted
from app.services import workspace

HOME = dict(jwt_secret='s' * 40, ip_hash_salt='', mcp_service_key='', environment='dev',
            platform_mode='local', web_bind='127.0.0.1', public_base_url='http://localhost:8080')


def _settings(**fields) -> Settings:
    return Settings.model_construct(**{**HOME, **fields})


def test_an_installation_that_does_not_say_which_mode_keeps_its_sign_in():
    assert Settings.model_fields['platform_mode'].default == 'course'


def test_the_local_mode_starts_on_the_own_computer():
    _settings().validate_security()


@pytest.mark.parametrize('open_to_others', [
    {'environment': 'production', 'ip_hash_salt': 'salt'},
    {'web_bind': '0.0.0.0'},
    {'web_bind': ''},
    {'web_bind': '192.0.2.10'},
    {'public_base_url': 'https://interop.example.org'},
    {'public_base_url': 'http://localhost.example.org'},
])
def test_the_local_mode_refuses_to_start_where_others_reach_it(open_to_others):
    with pytest.raises(RuntimeError, match='PLATFORM_MODE=local'):
        _settings(**open_to_others).validate_security()


def test_the_course_mode_may_be_open_to_the_network():
    _settings(platform_mode='course', web_bind='0.0.0.0').validate_security()


def test_nobody_agrees_on_terms_with_themselves():
    operator = dict(operator_name='X', operator_place='Bern', operator_email='x@example.org',
                    terms_version='2026-01-01')
    assert terms_accepted(None, _settings(**operator)) is True
    assert terms_accepted(None, _settings(**operator, platform_mode='course')) is False


def test_only_the_local_session_outlasts_a_day():
    assert _settings().session_hours > 24 * 300
    assert _settings(platform_mode='course', jwt_ttl_hours=12).session_hours == 12


def test_the_workspace_is_a_valid_course():
    from datetime import date
    from app.schemas import CourseCreate
    for schemas in (workspace.SCHEMAS, [f'my_{s}' for s in workspace.SCHEMAS]):
        CourseCreate(code=workspace.CODE, title='x', seat_count=1, schema_suffixes=schemas,
                     starts_on=date(2026, 1, 1), ends_on=workspace.NEVER_ENDS, grace_days=0)
