"""Provider status tracking, readiness truthfulness and credential isolation.

Regression cover for the 2026-07-24 incident. The central property under test is that
**readiness can never report READY while a dependency the assistant needs is DOWN** — the
service previously reported UP throughout a total chat outage because health only knew
about configuration and the database.
"""

from __future__ import annotations

import pytest

from app.ai.providers.status import (
    DEFAULT_FAILURE_THRESHOLD,
    FailureKind,
    ProviderRole,
    ProviderStatusRegistry,
    classify_failure,
    get_provider_status_registry,
    parse_groq_rate_limit_headers,
)
from app.config import CredentialProfile, Settings, get_settings
from app.health import ComponentStatus, check_readiness
from app.health.providers import check_embedding_provider, reset_probe_cache


@pytest.fixture(autouse=True)
def _clean():
    get_settings.cache_clear()
    get_provider_status_registry().reset()
    reset_probe_cache()
    yield
    get_settings.cache_clear()
    get_provider_status_registry().reset()
    reset_probe_cache()


# ------------------------------------------------------------------ failure classification
@pytest.mark.parametrize(
    ("exc", "expected"),
    [
        (Exception("429 You exceeded your current quota"), FailureKind.QUOTA_EXHAUSTED),
        (
            Exception("Rate limit reached for model `x` on tokens per day (TPD)"),
            FailureKind.QUOTA_EXHAUSTED,
        ),
        (RuntimeError("ollama not installed (ai-providers extra)"), FailureKind.NOT_INSTALLED),
        (RuntimeError("Grok/xAI API key not configured"), FailureKind.NOT_CONFIGURED),
        (Exception("HTTP 503: upstream unavailable"), FailureKind.UNAVAILABLE),
        (Exception("HTTP 401 unauthorized"), FailureKind.UNAUTHORIZED),
    ],
)
def test_classify_failure_recognises_real_provider_errors(exc, expected):
    """Strings are taken verbatim from the incident evidence."""
    kind, detail = classify_failure(exc)

    assert kind is expected
    assert detail  # a key-free, human-readable summary is always produced


def test_exported_status_carries_no_credential_fields():
    """The status surface feeds logs, metrics and reports — it must be secret-free by shape.

    Credentials are never passed in, so the guarantee worth pinning is structural: the
    exported record has no field that could carry one.
    """
    reg = ProviderStatusRegistry()
    reg.record_success(ProviderRole.GENERATION, "grok", model="openai/gpt-oss-120b")

    exported = reg.snapshot()[0]

    forbidden = ("key", "token", "secret", "authorization", "credential")
    offending = [k for k in exported if any(word in k.lower() for word in forbidden)]
    assert offending == [], f"status export exposes credential-shaped fields: {offending}"


# ------------------------------------------------------------------ rate-limit parsing
def test_parses_real_groq_headers():
    """Header names/values captured from a live Groq response."""
    snap = parse_groq_rate_limit_headers(
        {
            "x-ratelimit-limit-requests": "1000",
            "x-ratelimit-remaining-requests": "999",
            "x-ratelimit-limit-tokens": "8000",
            "x-ratelimit-remaining-tokens": "7924",
            "x-ratelimit-reset-tokens": "570ms",
        }
    )

    assert snap is not None
    assert snap.limit_tokens == 8000
    assert snap.remaining_tokens == 7924
    assert snap.remaining_token_ratio == pytest.approx(0.9905, abs=1e-4)


def test_absent_headers_yield_none_not_zero():
    """A provider that reports nothing must not look like a provider reporting 0 budget."""
    assert parse_groq_rate_limit_headers({}) is None


def test_no_quota_values_are_invented():
    snap = parse_groq_rate_limit_headers({"x-ratelimit-remaining-tokens": "10"})

    assert snap is not None
    assert snap.remaining_tokens == 10
    assert snap.limit_tokens is None  # not fabricated
    assert snap.remaining_token_ratio is None  # not derivable, so not reported


# ------------------------------------------------------------------ status derivation
def test_quota_failure_marks_provider_down():
    reg = ProviderStatusRegistry()
    reg.record_failure(
        ProviderRole.EMBEDDING,
        "gemini",
        kind=FailureKind.QUOTA_EXHAUSTED,
        detail="429 quota exceeded",
    )

    status = reg.get(ProviderRole.EMBEDDING, "gemini")

    assert status is not None
    assert status.is_quota_exhausted
    assert status.health()[0] == "down"


def test_success_after_quota_failure_clears_it():
    """Self-healing must be observed, not assumed — the quota window resets on its own."""
    reg = ProviderStatusRegistry()
    reg.record_failure(ProviderRole.EMBEDDING, "gemini", kind=FailureKind.QUOTA_EXHAUSTED)
    reg.record_success(ProviderRole.EMBEDDING, "gemini")

    status = reg.get(ProviderRole.EMBEDDING, "gemini")

    assert not status.is_quota_exhausted
    assert status.health()[0] == "up"


def test_consecutive_failures_trip_down():
    reg = ProviderStatusRegistry()
    for _ in range(DEFAULT_FAILURE_THRESHOLD):
        reg.record_failure(ProviderRole.GENERATION, "grok", kind=FailureKind.UNAVAILABLE)

    assert reg.get(ProviderRole.GENERATION, "grok").health()[0] == "down"


def test_low_remaining_budget_is_degraded_not_down():
    from app.ai.providers.status import RateLimitSnapshot

    reg = ProviderStatusRegistry()
    reg.record_success(
        ProviderRole.GENERATION,
        "grok",
        rate_limit=RateLimitSnapshot(limit_tokens=1000, remaining_tokens=20),
    )

    state, detail = reg.get(ProviderRole.GENERATION, "grok").health()

    assert state == "degraded"
    assert "remaining" in detail


def test_unknown_until_a_call_is_observed():
    reg = ProviderStatusRegistry()
    reg.record_success(ProviderRole.EMBEDDING, "gemini")
    reg.reset()

    assert reg.get(ProviderRole.EMBEDDING, "gemini") is None


# ------------------------------------------------------------------ readiness truthfulness
def test_embedding_provider_component_reflects_quota_failure(monkeypatch):
    monkeypatch.setenv("S4F_AI_EMBEDDING_PROVIDER", "gemini")
    get_settings.cache_clear()
    get_provider_status_registry().record_failure(
        ProviderRole.EMBEDDING, "gemini", kind=FailureKind.QUOTA_EXHAUSTED, detail="429"
    )

    component = check_embedding_provider(use_probe=False)

    assert component.status is ComponentStatus.DOWN


def test_capability_probe_alone_never_reports_up(monkeypatch):
    """A probe proves the credential, NOT the quota.

    During the outage ``list_models`` succeeded while every embed call was rejected, so
    treating a successful probe as UP would recreate the original lie.
    """
    monkeypatch.setenv("S4F_AI_EMBEDDING_PROVIDER", "gemini")
    get_settings.cache_clear()
    monkeypatch.setattr("app.health.providers.probe_embedding_capability", lambda: (True, None))

    component = check_embedding_provider(use_probe=True)

    assert component.status is ComponentStatus.DEGRADED
    assert "quota unverified" in (component.detail or "")


async def test_readiness_is_not_ready_when_embeddings_are_down(monkeypatch):
    """The property the incident violated."""
    monkeypatch.setenv("S4F_AI_EMBEDDING_PROVIDER", "gemini")
    get_settings.cache_clear()
    get_provider_status_registry().record_failure(
        ProviderRole.EMBEDDING, "gemini", kind=FailureKind.QUOTA_EXHAUSTED, detail="429"
    )

    async def _no_db():
        from app.health.checks import ComponentHealth

        return ComponentHealth("database", ComponentStatus.UP)

    monkeypatch.setattr("app.health.checks._check_database", _no_db)
    monkeypatch.setattr("app.health.providers.check_knowledge_base", _no_db)
    monkeypatch.setattr("app.health.providers.check_vector_search", _no_db)

    report = await check_readiness(use_probes=False)

    assert report.is_ready is False
    assert report.status is ComponentStatus.DOWN
    embedding = next(c for c in report.components if c.name == "embedding_provider")
    assert embedding.status is ComponentStatus.DOWN


# ------------------------------------------------------------------ credential isolation
def test_benchmark_profile_refuses_to_inherit_production_keys(monkeypatch):
    """Omission must fail — this is exactly how the serving quota was drained."""
    monkeypatch.setenv("S4F_AI_CREDENTIAL_PROFILE", "benchmark")
    monkeypatch.setenv("GOOGLE_API_KEY", "production-key")
    monkeypatch.setenv("GROK_API_KEY", "production-key")
    for scoped in ("S4F_AI_BENCHMARK_GEMINI_API_KEY", "S4F_AI_BENCHMARK_GROK_API_KEY"):
        monkeypatch.delenv(scoped, raising=False)
    get_settings.cache_clear()

    with pytest.raises(Exception, match="requires its own credentials"):
        Settings()


def test_benchmark_profile_uses_its_own_keys(monkeypatch):
    monkeypatch.setenv("S4F_AI_CREDENTIAL_PROFILE", "benchmark")
    monkeypatch.setenv("GOOGLE_API_KEY", "production-key")
    monkeypatch.setenv("GROK_API_KEY", "production-key")
    monkeypatch.setenv("S4F_AI_BENCHMARK_GEMINI_API_KEY", "benchmark-key")
    monkeypatch.setenv("S4F_AI_BENCHMARK_GROK_API_KEY", "benchmark-key")
    get_settings.cache_clear()

    settings = Settings()

    assert settings.ai.credential_profile is CredentialProfile.BENCHMARK
    assert settings.ai.gemini_api_key == "benchmark-key"
    assert settings.ai.grok_api_key == "benchmark-key"


def test_production_profile_uses_the_plain_variables(monkeypatch):
    monkeypatch.setenv("S4F_AI_CREDENTIAL_PROFILE", "production")
    monkeypatch.setenv("GOOGLE_API_KEY", "production-key")
    get_settings.cache_clear()

    assert Settings().ai.gemini_api_key == "production-key"


def test_credential_fingerprint_is_not_reversible():
    from app.config import credential_fingerprint

    fp = credential_fingerprint("gsk_supersecretvalue")

    assert fp is not None
    assert "gsk_" not in fp
    assert len(fp) == 12
    assert credential_fingerprint("gsk_supersecretvalue") == fp  # stable
    assert credential_fingerprint("different") != fp
    assert credential_fingerprint(None) is None


def test_production_environment_requires_production_profile(monkeypatch):
    from app.core.boot_validation import BootValidationResult, _validate_credential_isolation

    monkeypatch.setenv("S4F_ENVIRONMENT", "production")
    monkeypatch.setenv("S4F_SECURITY_JWT_SECRET", "y" * 48)
    monkeypatch.setenv("S4F_AI_CREDENTIAL_PROFILE", "development")
    get_settings.cache_clear()

    result = BootValidationResult()
    _validate_credential_isolation(result)

    assert any("non-production credentials" in f for f in result.fatal)
