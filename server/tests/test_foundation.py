"""Foundation smoke tests (Phase 2.1).

These prove the engineering platform is wired correctly so CI has a green gate.
They exercise config loading, structured logging channels/context, and the error
envelope contract — NOT business logic (there is none yet).
"""

from __future__ import annotations

import pytest

from app.config.settings import Environment, Settings, get_settings
from app.exceptions import (
    ErrorCategory,
    ErrorEnvelope,
    ValidationError,
)
from app.logging import LogChannel, get_logger
from app.logging.context import correlation_id_var


@pytest.mark.unit
def test_settings_defaults_are_valid() -> None:
    settings = Settings()
    assert settings.app_name == "skills4future-chat-agent"
    assert settings.environment is Environment.DEVELOPMENT
    assert settings.api_version == "v1"
    # Feature flags default OFF (HLD §19).
    assert settings.feature_flags.voice_channel is False
    assert settings.is_production is False


@pytest.mark.unit
def test_get_settings_is_memoized() -> None:
    assert get_settings() is get_settings()


@pytest.mark.unit
def test_all_nine_log_channels_present() -> None:
    """LLD §10 mandates exactly nine channels."""
    expected = {
        "application",
        "ai",
        "audit",
        "security",
        "performance",
        "prompt",
        "retrieval",
        "evaluation",
        "cost",
    }
    assert {c.value for c in LogChannel} == expected


@pytest.mark.unit
def test_logger_emits_with_channel(caplog: pytest.LogCaptureFixture) -> None:
    log = get_logger(LogChannel.APPLICATION)
    with caplog.at_level("INFO"):
        log.info("service.started", extra={"event": "startup"})
    assert any(r.channel == "application" for r in caplog.records)  # type: ignore[attr-defined]


@pytest.mark.unit
def test_error_envelope_carries_context(request_context: str) -> None:
    """AICD §12: envelope links to correlation id from context."""
    envelope = ErrorEnvelope.from_exception(
        ValidationError("bad input", code="validation.invalid_input")
    )
    assert envelope.category is ErrorCategory.VALIDATION
    assert envelope.code == "validation.invalid_input"
    assert envelope.correlation_id == request_context
    assert envelope.retryable is False


@pytest.mark.unit
def test_context_var_isolation() -> None:
    """Correlation id defaults to None when unset (no leakage across contexts)."""
    correlation_id_var.set(None)
    assert correlation_id_var.get() is None
