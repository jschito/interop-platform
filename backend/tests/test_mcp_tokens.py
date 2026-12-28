"""Personal MCP tokens: what is stored, and who may ask whether a token is good."""

import pytest
from pydantic import ValidationError

from app.config import Settings
from app.routers.tokens import (
    MAX_DAYS,
    TokenCreate,
    looks_like_token,
    new_token,
    service_key_ok,
    token_hash,
)


def _settings(key: str) -> Settings:
    return Settings(
        APP_DB_DSN='postgresql://x', COURSE_DB_DSN='postgresql://x', JWT_SECRET='s' * 40,
        APP_ENCRYPTION_KEY='x', IP_HASH_SALT='salt', MCP_SERVICE_KEY=key,
    )


def test_a_token_is_random_prefixed_and_stored_only_as_its_hash():
    a, b = new_token(), new_token()
    assert a != b and a.startswith('gk_') and len(a) == 46
    assert looks_like_token(a)
    assert len(token_hash(a)) == 64 and a not in token_hash(a)


def test_only_the_configured_service_key_opens_introspection():
    key = 'k' * 40
    assert service_key_ok(_settings(key), key)
    assert not service_key_ok(_settings(key), 'k' * 39)
    assert not service_key_ok(_settings(key), None)
    # no key configured: nobody passes, not even an empty header
    assert not service_key_ok(_settings(''), '')


def test_validity_is_capped():
    assert TokenCreate(name='Kurs').days == 30
    with pytest.raises(ValidationError):
        TokenCreate(name='Kurs', days=MAX_DAYS + 1)
    with pytest.raises(ValidationError):
        TokenCreate(name='', days=5)


def test_a_short_service_key_refuses_to_start():
    with pytest.raises(RuntimeError, match='MCP_SERVICE_KEY'):
        _settings('short').validate_security()
