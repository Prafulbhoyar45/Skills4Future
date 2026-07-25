"""OpenAI embedding adapter — procurement readiness (ADR-015 TASK 7).

The adapter exists so adopting OpenAI is a configuration change plus a KB rebuild, never an
application code change. These tests pin that contract without a credential and without
activating the provider.

Not covered here: a live API call. No credential exists in this environment, so that is
Gate 0 of the migration plan rather than something asserted on faith.
"""

from __future__ import annotations

import typing

import pytest

from app.ai.providers.adapters import (
    GeminiEmbeddingAdapter,
    OpenAIEmbeddingAdapter,
    build_embedding_adapter,
)
from app.ai.providers.base import ProviderType
from app.config import get_settings


@pytest.fixture(autouse=True)
def _clear_settings():
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_openai_selectable_by_configuration_alone(monkeypatch):
    """Procurement must not require a code change."""
    monkeypatch.setenv("S4F_AI_EMBEDDING_PROVIDER", "openai")
    monkeypatch.setenv("S4F_AI_OPENAI_API_KEY", "sk-test")
    monkeypatch.setenv("S4F_DB_EMBEDDING_DIMENSION", "1536")
    get_settings.cache_clear()

    adapter = build_embedding_adapter(ProviderType.OPENAI)

    assert isinstance(adapter, OpenAIEmbeddingAdapter)
    assert adapter.dimension("text-embedding-3-small") == 1536


def test_runtime_embedding_provider_is_deployed_gemini():
    """Deployed runtime embedding provider is hosted Gemini (gemini-embedding-001) after the
    Ollama→Gemini migration; the Gemini adapter is the default embedder (no self-hosted server)."""
    assert get_settings().ai.embedding_provider == "gemini"
    assert isinstance(build_embedding_adapter(ProviderType.GEMINI), GeminiEmbeddingAdapter)


def test_openai_is_in_the_supported_allow_list():
    from app.core.boot_validation import SUPPORTED_EMBEDDING_PROVIDERS

    assert "openai" in SUPPORTED_EMBEDDING_PROVIDERS
    assert "gemini" in SUPPORTED_EMBEDDING_PROVIDERS


async def test_openai_adapter_requires_a_credential(monkeypatch):
    monkeypatch.delenv("S4F_AI_OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    get_settings.cache_clear()

    with pytest.raises(RuntimeError, match="OpenAI API key not configured"):
        await OpenAIEmbeddingAdapter(1536).embed(["x"], model="text-embedding-3-small")


async def test_openai_adapter_rejects_wrong_dimension(monkeypatch):
    """A provider returning the wrong width must never reach the vector column."""
    import httpx

    monkeypatch.setenv("S4F_AI_OPENAI_API_KEY", "sk-test")
    get_settings.cache_clear()

    class _Resp:
        status_code = 200
        headers: typing.ClassVar[dict[str, str]] = {}

        @staticmethod
        def json():
            return {"data": [{"index": 0, "embedding": [0.1] * 768}]}

    class _Client:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_a):
            return False

        async def post(self, *_a, **_k):
            return _Resp()

    monkeypatch.setattr(httpx, "AsyncClient", lambda **_k: _Client())

    with pytest.raises(RuntimeError, match="768 dimensions, expected 1536"):
        await OpenAIEmbeddingAdapter(1536).embed(["x"], model="text-embedding-3-small")


def test_openai_produces_a_distinct_embedding_space(monkeypatch):
    """Switching provider must change the space, so activation is gated."""
    from app.ai.embeddings.space import runtime_embedding_space

    monkeypatch.setenv("S4F_AI_EMBEDDING_PROVIDER", "gemini")
    monkeypatch.setenv("S4F_AI_EMBEDDING_MODEL", "gemini-embedding-001")
    get_settings.cache_clear()
    gemini_space = runtime_embedding_space()

    monkeypatch.setenv("S4F_AI_EMBEDDING_PROVIDER", "openai")
    monkeypatch.setenv("S4F_AI_EMBEDDING_MODEL", "text-embedding-3-small")
    get_settings.cache_clear()
    openai_space = runtime_embedding_space()

    assert gemini_space.space_id != openai_space.space_id
    assert not gemini_space.is_compatible_with(openai_space)
    # Distinct spaces, same runtime dimension (deployed Gemini = 1536) — enables coexistence/rollback.
    assert gemini_space.dimension == openai_space.dimension == 1536
