"""Regression: the embedding factory must never silently substitute mock vectors.

Incident evidence (2026-07-24): `build_embedding_adapter` returned `MockEmbeddingProvider`
for every provider except Gemini. Because the same factory feeds both the chat retrieval
path and the ingestion loader, a mis-set `S4F_AI_EMBEDDING_PROVIDER` would have produced
query vectors from a different space than the stored ones — retrieval returns arbitrary
chunks at high apparent similarity and the model answers confidently from the wrong
context, instead of abstaining. `.env.example` shipped `S4F_AI_EMBEDDING_PROVIDER=ollama`,
so this was reachable from the documented configuration.
"""

from __future__ import annotations

import pytest

from app.ai.providers.adapters import MockEmbeddingProvider, build_embedding_adapter
from app.ai.providers.base import ProviderType
from app.config import get_settings

# Providers WITH a real embedding adapter. Keep in step with build_embedding_adapter —
# ADR-015 added OpenAI so procurement needs no code change.
IMPLEMENTED = {ProviderType.GEMINI, ProviderType.OPENAI, ProviderType.OLLAMA}
NON_GEMINI = [p for p in ProviderType if p not in IMPLEMENTED]


@pytest.fixture(autouse=True)
def _clear_settings_cache():
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.mark.parametrize("provider", NON_GEMINI, ids=lambda p: p.value)
def test_rejects_providers_without_a_real_embedder(provider, monkeypatch):
    """Fail fast rather than degrade to mock vectors."""
    monkeypatch.delenv("S4F_AI_ALLOW_MOCK_EMBEDDINGS", raising=False)
    get_settings.cache_clear()

    with pytest.raises(ValueError, match="Refusing to fall back"):
        build_embedding_adapter(provider)


@pytest.mark.parametrize("provider", NON_GEMINI, ids=lambda p: p.value)
def test_mock_still_available_behind_explicit_opt_in(provider, monkeypatch):
    """Tests/offline runs keep the deterministic embedder — but must ask for it."""
    monkeypatch.setenv("S4F_AI_ALLOW_MOCK_EMBEDDINGS", "true")
    get_settings.cache_clear()

    assert isinstance(build_embedding_adapter(provider), MockEmbeddingProvider)


def test_gemini_is_unaffected_by_the_guard(monkeypatch):
    """The production provider builds without the opt-in."""
    monkeypatch.delenv("S4F_AI_ALLOW_MOCK_EMBEDDINGS", raising=False)
    get_settings.cache_clear()

    adapter = build_embedding_adapter(ProviderType.GEMINI)

    assert not isinstance(adapter, MockEmbeddingProvider)
    settings = get_settings()
    assert adapter.dimension(settings.ai.embedding_model) == settings.database.embedding_dimension


def test_default_is_off_so_the_guard_is_active_out_of_the_box(monkeypatch):
    monkeypatch.delenv("S4F_AI_ALLOW_MOCK_EMBEDDINGS", raising=False)
    get_settings.cache_clear()

    assert get_settings().ai.allow_mock_embeddings is False
