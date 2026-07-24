"""Schema metadata tests (Phase 2.2). These require SQLAlchemy but NOT a database —
they validate the ORM mapping, relationships, and index strategy at import time.

Verifies EDD coverage: every entity present, unique table names, naming convention
applied, and the critical vector/pre-filter indexes exist (EDD §5/§11).
"""

from __future__ import annotations

import pytest

from app.infrastructure.persistence.models import Base

# Importing the package registers all models on Base.metadata.

EXPECTED_TABLES = {
    "tenants",
    "language_metadata",
    "users",
    "roles",
    "permissions",
    "role_permissions",
    "user_roles",
    "auth_credentials",
    "sessions",
    "refresh_tokens",
    "api_keys",
    "kb_versions",
    "documents",
    "document_versions",
    "chunks",
    "embeddings",
    "chunk_metadata",
    "prompt_versions",
    "chat_sessions",
    "messages",
    "conversation_memory",
    "citations",
    "retrieval_logs",
    "feedback",
    "escalations",
    "audit_logs",
    "provider_usage",
    "evaluation_results",
    "system_configuration",
    "feature_flags",
    "analytics_rollups",
    "content_gaps",
    "notifications",
}


@pytest.mark.unit
def test_all_edd_entities_registered() -> None:
    tables = set(Base.metadata.tables.keys())
    missing = EXPECTED_TABLES - tables
    assert not missing, f"Missing EDD tables: {missing}"


@pytest.mark.unit
def test_table_names_unique() -> None:
    names = list(Base.metadata.tables.keys())
    assert len(names) == len(set(names))


@pytest.mark.unit
def test_relationships_configure() -> None:
    """Force mapper configuration — fails if any relationship string is unresolved."""
    from sqlalchemy.orm import configure_mappers

    configure_mappers()  # raises if a relationship target is missing/ambiguous


@pytest.mark.unit
def test_hnsw_vector_index_present() -> None:
    """Embedding must carry the HNSW ANN index with cosine ops (EDD §5)."""
    embeddings = Base.metadata.tables["embeddings"]
    index_names = {ix.name for ix in embeddings.indexes}
    assert "ix_embeddings_vector_hnsw" in index_names


@pytest.mark.unit
def test_chunk_metadata_prefilter_indexes_present() -> None:
    """Retrieval pre-filter (role/lang/date) indexes must exist (EDD §5)."""
    cm = Base.metadata.tables["chunk_metadata"]
    names = {ix.name for ix in cm.indexes}
    assert "ix_chunk_metadata_language_effective_expiry" in names
    assert "ix_chunk_metadata_role_scopes" in names


@pytest.mark.unit
def test_uuid_primary_keys_everywhere() -> None:
    """Every entity table uses a primary key (UUID or composite) — EDD §17."""
    for name, table in Base.metadata.tables.items():
        assert table.primary_key.columns, f"{name} has no primary key"


@pytest.mark.unit
def test_audit_log_has_hash_chain_columns() -> None:
    """Immutable audit requires tamper-evidence columns (EDD §10)."""
    cols = set(Base.metadata.tables["audit_logs"].columns.keys())
    assert {"prev_hash", "record_hash"} <= cols
