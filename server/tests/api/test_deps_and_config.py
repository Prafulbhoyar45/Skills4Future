"""Dependency-injection & configuration tests (Phase 2.3, LLD §9/§12)."""

from __future__ import annotations

import pytest

from app.api.deps.providers import get_repository_factory, get_settings_dep
from app.config import Settings
from app.infrastructure.persistence.models import Tenant
from app.infrastructure.persistence.repositories.base import BaseRepository


@pytest.mark.unit
def test_settings_provider_returns_settings() -> None:
    settings = get_settings_dep()
    assert isinstance(settings, Settings)


@pytest.mark.unit
def test_settings_groups_present_and_flags_off() -> None:
    s = Settings()
    assert s.server.port == 8000
    assert s.security.rate_limit_enabled is False  # placeholder, not enforced
    assert s.observability.metrics_enabled is True
    assert s.database.embedding_dimension == 1536  # deployed: Gemini gemini-embedding-001 (Ollama→Gemini migration)
    assert s.feature_flags.voice_channel is False
    assert s.is_production is False


@pytest.mark.unit
def test_repository_factory_builds_generic_repository() -> None:
    # The factory only stores the session; no DB call is made constructing a repo.
    factory = get_repository_factory(session=object())  # type: ignore[arg-type]
    repo = factory(Tenant)
    assert isinstance(repo, BaseRepository)
    assert repo.model is Tenant


@pytest.mark.unit
def test_metrics_registry_records() -> None:
    from app.observability import get_metrics

    metrics = get_metrics()
    metrics.increment("test_counter")
    metrics.observe("test_hist", 12.5)
    snap = metrics.snapshot()
    assert "counters" in snap and "histograms" in snap
