"""Acceptance of the terms of use: the rule that decides whether an account is asked again.

`terms_accepted` is what the registration, the seat claim and the frontend gate all
rest on, so its edge cases are pinned here: never accepted, accepted an older version,
accepted the current one.
"""
import pytest
from pydantic import ValidationError

from app.config import Settings
from app.schemas import RegisterRequest, UserOut
from app.security import terms_accepted


def _settings(version: str = '2026-12-28') -> Settings:
    # Terms are the operator's: the rule below applies where one is configured.
    return Settings.model_construct(
        terms_version=version, operator_name='Kursanbieter AG',
        operator_place='Bern, Schweiz', operator_email='kurse@example.org',
    )


def test_never_accepted_is_not_accepted():
    assert terms_accepted(None, _settings()) is False
    assert terms_accepted('', _settings()) is False


def test_current_version_is_accepted():
    assert terms_accepted('2026-12-28', _settings('2026-12-28')) is True


def test_older_version_is_asked_again():
    assert terms_accepted('2026-12-28', _settings('2027-03-01')) is False


def test_a_newer_stored_version_does_not_count_either():
    # After a rollback of TERMS_VERSION the text on screen is the older one; an
    # acceptance of a text the user no longer sees is not an acceptance of this one.
    assert terms_accepted('2027-03-01', _settings('2026-12-28')) is False


def test_without_an_operator_there_are_no_terms_to_accept():
    nobody = Settings.model_construct(terms_version='2026-12-28')
    assert nobody.operator_configured is False
    assert terms_accepted(None, nobody) is True
    assert terms_accepted('2020-01-01', nobody) is True


def test_registration_does_not_assume_acceptance():
    body = RegisterRequest(
        email='a@example.org',
        password='x' * 12,
        course_code='iat27',
        enrollment_key='key',
    )
    assert body.accept_terms is False


def test_registration_rejects_a_non_boolean_acceptance():
    with pytest.raises(ValidationError):
        RegisterRequest(
            email='a@example.org',
            password='x' * 12,
            course_code='iat27',
            enrollment_key='key',
            accept_terms='perhaps',
        )


def test_user_out_defaults_to_not_accepted():
    user = UserOut(id='1', email='a@example.org', display_name='', role='student')
    assert user.terms_accepted is False
