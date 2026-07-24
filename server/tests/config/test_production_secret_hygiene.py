"""RC1 remediation H-1: production fail-fast for weak/default JWT secrets.

Verifies the settings layer REFUSES to start in production with the insecure development
default (or a too-short secret), while leaving non-production behaviour unchanged.
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.config.settings import (
    DEV_JWT_SECRET,
    MIN_PRODUCTION_JWT_SECRET_LENGTH,
    Environment,
    SecuritySettings,
    Settings,
)

STRONG_SECRET = "x" * MIN_PRODUCTION_JWT_SECRET_LENGTH


@pytest.mark.unit
def test_production_rejects_default_jwt_secret() -> None:
    with pytest.raises(ValidationError) as exc:
        Settings(
            environment=Environment.PRODUCTION,
            security=SecuritySettings(jwt_secret=DEV_JWT_SECRET),
        )
    assert "insecure development default" in str(exc.value)


@pytest.mark.unit
def test_production_rejects_short_jwt_secret() -> None:
    with pytest.raises(ValidationError) as exc:
        Settings(
            environment=Environment.PRODUCTION,
            security=SecuritySettings(jwt_secret="short-secret"),
        )
    assert "at least" in str(exc.value)


@pytest.mark.unit
def test_production_accepts_strong_jwt_secret() -> None:
    settings = Settings(
        environment=Environment.PRODUCTION,
        security=SecuritySettings(jwt_secret=STRONG_SECRET),
    )
    assert settings.is_production
    assert settings.security.jwt_secret == STRONG_SECRET


@pytest.mark.unit
@pytest.mark.parametrize(
    "env", [Environment.DEVELOPMENT, Environment.QA, Environment.STAGING]
)
def test_non_production_still_allows_dev_default(env: Environment) -> None:
    """Backward compatibility: local/dev/CI flows are unaffected by the new guard."""
    settings = Settings(environment=env, security=SecuritySettings(jwt_secret=DEV_JWT_SECRET))
    assert settings.security.jwt_secret == DEV_JWT_SECRET
    assert not settings.is_production
