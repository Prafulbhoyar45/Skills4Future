"""Boot-validation safeguards (post-incident, 2026-07-24).

Each test pins one condition that the service previously tolerated silently. The
fatal/non-fatal split is itself under test: misconfiguration that can only produce wrong
answers must abort startup, while transient quota exhaustion must NOT — a crash-looping
service cannot recover when the quota window resets.
"""

from __future__ import annotations

from contextlib import asynccontextmanager

import pytest

from app.config import get_settings
from app.core.boot_validation import (
    BootValidationError,
    BootValidationResult,
    enforce_boot_validation,
    validate_mock_providers_disabled,
    validate_provider_selection,
    validate_vector_space_compatibility,
)


@pytest.fixture(autouse=True)
def _clear_settings():
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def _result() -> BootValidationResult:
    return BootValidationResult()


# --------------------------------------------------------------------- provider selection
def test_unknown_embedding_provider_is_fatal(monkeypatch):
    monkeypatch.setenv("S4F_AI_EMBEDDING_PROVIDER", "definitely-not-a-provider")
    get_settings.cache_clear()

    res = _result()
    validate_provider_selection(res)

    assert res.fatal
    assert "not a known provider" in res.fatal[0]
    assert not res.ok


def test_unsupported_embedding_provider_is_fatal(monkeypatch):
    """'claude' is a real ProviderType but has no embedding adapter.

    ADR-016 promoted 'ollama' to a supported embedding provider (Contract v2, self-hosted),
    so the unsupported case is now demonstrated with a provider that genuinely lacks one.
    """
    monkeypatch.setenv("S4F_AI_EMBEDDING_PROVIDER", "claude")
    get_settings.cache_clear()

    res = _result()
    validate_provider_selection(res)

    assert any("no real adapter" in f for f in res.fatal)


def test_missing_embedding_credential_is_fatal(monkeypatch):
    for var in ("S4F_AI_GEMINI_API_KEY", "GOOGLE_API_KEY"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("S4F_AI_EMBEDDING_PROVIDER", "gemini")
    get_settings.cache_clear()

    res = _result()
    validate_provider_selection(res)

    assert any("no API credential" in f for f in res.fatal)


def test_valid_selection_passes(monkeypatch):
    monkeypatch.setenv("S4F_AI_EMBEDDING_PROVIDER", "gemini")
    monkeypatch.setenv("S4F_AI_GEMINI_API_KEY", "test-key-value")
    monkeypatch.setenv("S4F_AI_LLM_PROVIDER", "grok")
    monkeypatch.setenv("S4F_AI_GROK_API_KEY", "test-key-value")
    get_settings.cache_clear()

    res = _result()
    validate_provider_selection(res)

    assert res.ok, res.fatal


# --------------------------------------------------------------------- mock providers
def test_mock_embeddings_in_production_is_fatal(monkeypatch):
    monkeypatch.setenv("S4F_ENVIRONMENT", "production")
    monkeypatch.setenv("S4F_AI_ALLOW_MOCK_EMBEDDINGS", "true")
    monkeypatch.setenv("S4F_SECURITY_JWT_SECRET", "x" * 48)  # unrelated prod gate
    get_settings.cache_clear()

    res = _result()
    validate_mock_providers_disabled(res)

    assert any("ALLOW_MOCK_EMBEDDINGS" in f for f in res.fatal)


def test_mock_embeddings_outside_production_warns_only(monkeypatch):
    monkeypatch.setenv("S4F_ENVIRONMENT", "development")
    monkeypatch.setenv("S4F_AI_ALLOW_MOCK_EMBEDDINGS", "true")
    get_settings.cache_clear()

    res = _result()
    validate_mock_providers_disabled(res)

    assert res.ok
    assert res.warnings


# --------------------------------------------------------------------- embedding space
# The validator now reads three independent facts (active KB row, physical column
# dimension, physical index operator class), so the fake engine dispatches on the SQL.
class _FakeResult:
    def __init__(self, rows):
        self._rows = rows

    def all(self):
        return self._rows

    def first(self):
        return self._rows[0] if self._rows else None


class _FakeConn:
    def __init__(self, *, kb_row, column_type, indexdef):
        self._kb_row = kb_row
        self._column_type = column_type
        self._indexdef = indexdef

    async def execute(self, statement, *_a, **_k):
        sql = str(statement)
        if "pg_indexes" in sql:
            return _FakeResult([(self._indexdef,)] if self._indexdef else [])
        if "format_type" in sql:
            return _FakeResult([(self._column_type,)] if self._column_type else [])
        if "FROM kb_versions" in sql:
            return _FakeResult([self._kb_row] if self._kb_row else [])
        return _FakeResult([])


class _FakeEngine:
    def __init__(self, **kwargs):
        self._kwargs = kwargs

    @asynccontextmanager
    async def _cm(self):
        yield _FakeConn(**self._kwargs)

    def connect(self):
        return self._cm()


def _kb_row(provider, model, dimension, metric="cosine"):
    """Shape of the row returned by `load_active_kb`."""
    import uuid as _uuid

    return (
        _uuid.uuid4(),
        3,  # id, version_number
        provider,
        model,
        dimension,
        metric,  # recorded embedding space
        "l2",
        "1",
        "spaceid",  # normalization, schema_version, space_id
        131,
        131,  # chunk_count, embedding_count
    )


def _patch_engine(
    monkeypatch,
    *,
    kb_row,
    column_type="vector(1536)",
    indexdef="CREATE INDEX ... USING hnsw (vector vector_cosine_ops)",
):
    import app.infrastructure.persistence.engine as eng

    monkeypatch.setattr(
        eng,
        "get_engine",
        lambda: _FakeEngine(kb_row=kb_row, column_type=column_type, indexdef=indexdef),
    )


def _configure_runtime(
    monkeypatch, provider="gemini", model="gemini-embedding-001", dimension="1536", metric="cosine"
):
    monkeypatch.setenv("S4F_AI_EMBEDDING_PROVIDER", provider)
    monkeypatch.setenv("S4F_AI_EMBEDDING_MODEL", model)
    monkeypatch.setenv("S4F_DB_EMBEDDING_DIMENSION", dimension)
    monkeypatch.setenv("S4F_DB_DISTANCE_METRIC", metric)
    get_settings.cache_clear()


async def test_matching_embedding_space_passes(monkeypatch):
    _configure_runtime(monkeypatch)
    _patch_engine(monkeypatch, kb_row=_kb_row("gemini", "gemini-embedding-001", 1536))

    res = _result()
    await validate_vector_space_compatibility(res)

    assert res.ok, res.fatal


async def test_provider_mismatch_is_fatal(monkeypatch):
    """Stored vectors from a different provider must abort startup.

    Undetectable downstream: pgvector still returns an ordering, so the assistant answers
    confidently from chunks selected by a meaningless distance.
    """
    _configure_runtime(monkeypatch)
    _patch_engine(monkeypatch, kb_row=_kb_row("openai", "text-embedding-3-small", 1536))

    res = _result()
    await validate_vector_space_compatibility(res)

    assert any("embedding space mismatch" in f for f in res.fatal)


async def test_dimension_mismatch_is_fatal(monkeypatch):
    _configure_runtime(monkeypatch)
    _patch_engine(monkeypatch, kb_row=_kb_row("gemini", "gemini-embedding-001", 768))

    res = _result()
    await validate_vector_space_compatibility(res)

    assert res.fatal


async def test_physical_column_dimension_mismatch_is_fatal(monkeypatch):
    """Config says 1536 but the column is vector(768) — every space id would be a fiction."""
    _configure_runtime(monkeypatch)
    _patch_engine(
        monkeypatch,
        kb_row=_kb_row("gemini", "gemini-embedding-001", 1536),
        column_type="vector(768)",
    )

    res = _result()
    await validate_vector_space_compatibility(res)

    assert any("vector(768)" in f for f in res.fatal)


async def test_index_metric_mismatch_is_fatal(monkeypatch):
    """Index built for L2 while the runtime assumes cosine — wrong geometry on every search."""
    _configure_runtime(monkeypatch, metric="cosine")
    _patch_engine(
        monkeypatch,
        kb_row=_kb_row("gemini", "gemini-embedding-001", 1536),
        indexdef="CREATE INDEX ... USING hnsw (vector vector_l2_ops)",
    )

    res = _result()
    await validate_vector_space_compatibility(res)

    assert any("vector_l2_ops" in f for f in res.fatal)


async def test_indeterminate_space_is_fatal(monkeypatch):
    """A KB whose space cannot be determined must not be served — refuse, never guess."""
    _configure_runtime(monkeypatch)
    _patch_engine(monkeypatch, kb_row=_kb_row(None, None, None, None))

    res = _result()
    await validate_vector_space_compatibility(res)

    assert any("indeterminate" in f or "no determinable" in f for f in res.fatal)


# --------------------------------------------------------------------- enforcement
async def test_enforce_raises_on_fatal(monkeypatch):
    monkeypatch.setenv("S4F_AI_EMBEDDING_PROVIDER", "nonsense")
    get_settings.cache_clear()

    with pytest.raises(BootValidationError):
        await enforce_boot_validation(verify_capability=False)
