"""Embedding-space governance (ADR-015).

The property under test is that vectors are only ever compared within one geometry. A
space mismatch is the single failure mode with **no downstream symptom** — pgvector returns
an ordering, grounding scores it, citations resolve — so it must be refused, never handled.
"""

from __future__ import annotations

import pytest

from app.ai.embeddings.space import (
    EMBEDDING_SCHEMA_VERSION,
    DistanceMetric,
    EmbeddingSpace,
    IncompatibleEmbeddingSpaceError,
    Normalization,
    runtime_embedding_space,
)
from app.ai.embeddings.workload_governance import (
    BulkWorkload,
    ProductionQuotaProtectionError,
    require_non_production_credentials,
)
from app.config import get_settings

GEMINI_1536 = EmbeddingSpace("gemini", "gemini-embedding-001", 1536)


@pytest.fixture(autouse=True)
def _clear_settings():
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


# ------------------------------------------------------------------ space identity
def test_space_id_is_deterministic_and_stable():
    """The id must be reproducible across processes — it gates activation and startup."""
    assert GEMINI_1536.space_id == EmbeddingSpace("gemini", "gemini-embedding-001", 1536).space_id
    assert len(GEMINI_1536.space_id) == 16


def test_space_id_matches_the_value_backfilled_by_sql():
    """The migration computes this id in SQL; both implementations must agree.

    Verified against the live database after migration bee1511f3dc8.
    """
    assert GEMINI_1536.space_id == "e5f577f324510cd7"


@pytest.mark.parametrize(
    "other",
    [
        EmbeddingSpace("openai", "gemini-embedding-001", 1536),  # provider
        EmbeddingSpace("gemini", "text-embedding-3-small", 1536),  # model
        EmbeddingSpace("gemini", "gemini-embedding-001", 1024),  # dimension
        EmbeddingSpace("gemini", "gemini-embedding-001", 1536, DistanceMetric.L2),
        EmbeddingSpace("gemini", "gemini-embedding-001", 1536, normalization=Normalization.NONE),
        EmbeddingSpace("gemini", "gemini-embedding-001", 1536, schema_version="2"),
    ],
    ids=["provider", "model", "dimension", "metric", "normalization", "schema_version"],
)
def test_every_geometry_component_changes_the_space(other):
    """Anything that alters geometry must produce a different, incompatible space."""
    assert other.space_id != GEMINI_1536.space_id
    assert not GEMINI_1536.is_compatible_with(other)


def test_compatibility_requires_exact_identity():
    assert GEMINI_1536.is_compatible_with(EmbeddingSpace("gemini", "gemini-embedding-001", 1536))
    assert not GEMINI_1536.is_compatible_with(None)


def test_legacy_label_round_trips():
    """Existing rows carry `provider:model`; backfill depends on this shape."""
    assert GEMINI_1536.model_version_label == "gemini:gemini-embedding-001"


def test_schema_version_participates_in_identity():
    assert EMBEDDING_SCHEMA_VERSION in GEMINI_1536.describe()


# ------------------------------------------------------------------ metric ↔ pgvector
@pytest.mark.parametrize(
    ("metric", "ops", "operator"),
    [
        (DistanceMetric.COSINE, "vector_cosine_ops", "<=>"),
        (DistanceMetric.L2, "vector_l2_ops", "<->"),
        (DistanceMetric.INNER_PRODUCT, "vector_ip_ops", "<#>"),
    ],
)
def test_metric_maps_to_the_pgvector_operator_class(metric, ops, operator):
    """Startup compares these against the REAL index definition."""
    assert metric.pgvector_ops == ops
    assert metric.operator == operator


def test_runtime_space_reflects_configuration(monkeypatch):
    monkeypatch.setenv("S4F_AI_EMBEDDING_PROVIDER", "gemini")
    monkeypatch.setenv("S4F_AI_EMBEDDING_MODEL", "gemini-embedding-001")
    monkeypatch.setenv("S4F_DB_EMBEDDING_DIMENSION", "1536")
    monkeypatch.setenv("S4F_DB_DISTANCE_METRIC", "cosine")
    get_settings.cache_clear()

    assert runtime_embedding_space().space_id == GEMINI_1536.space_id


def test_incompatibility_error_names_both_spaces():
    """An operator must be able to act on the message without reading source."""
    other = EmbeddingSpace("openai", "text-embedding-3-small", 1536)
    message = str(IncompatibleEmbeddingSpaceError(GEMINI_1536, other))

    assert "gemini-embedding-001" in message
    assert "text-embedding-3-small" in message
    assert "refusing to serve" in message.lower()


# ------------------------------------------------------------------ workload governance
@pytest.mark.parametrize("workload", list(BulkWorkload))
def test_bulk_workloads_blocked_on_production_credentials(workload, monkeypatch):
    """The control that would have prevented the 2026-07-24 outage."""
    monkeypatch.setenv("S4F_AI_CREDENTIAL_PROFILE", "production")
    get_settings.cache_clear()

    with pytest.raises(ProductionQuotaProtectionError, match="REFUSING"):
        require_non_production_credentials(workload)


@pytest.mark.parametrize("profile", ["benchmark", "evaluation"])
def test_bulk_workloads_allowed_on_dedicated_credentials(profile, monkeypatch):
    monkeypatch.setenv("S4F_AI_CREDENTIAL_PROFILE", profile)
    monkeypatch.setenv(f"S4F_AI_{profile.upper()}_GEMINI_API_KEY", "scoped-key")
    monkeypatch.setenv(f"S4F_AI_{profile.upper()}_GROK_API_KEY", "scoped-key")
    get_settings.cache_clear()

    require_non_production_credentials(BulkWorkload.BENCHMARK)  # must not raise


def test_block_message_tells_the_operator_exactly_what_to_set(monkeypatch):
    monkeypatch.setenv("S4F_AI_CREDENTIAL_PROFILE", "production")
    get_settings.cache_clear()

    with pytest.raises(ProductionQuotaProtectionError) as exc:
        require_non_production_credentials(BulkWorkload.MASS_EMBEDDING)

    message = str(exc.value)
    assert "S4F_AI_CREDENTIAL_PROFILE=benchmark" in message
    assert "S4F_AI_BENCHMARK_GEMINI_API_KEY" in message
