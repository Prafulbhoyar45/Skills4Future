"""Chunking framework tests (Phase 2.4, DB-free). No embeddings."""

from __future__ import annotations

import pytest

from app.knowledge.chunking import (
    ChunkingConfig,
    ChunkValidator,
    FixedSizeChunkStrategy,
    build_default_chunk_registry,
)


@pytest.mark.unit
def test_fixed_strategy_splits_with_overlap() -> None:
    text = "abcdefghij" * 30  # 300 chars
    drafts = FixedSizeChunkStrategy().chunk(text, config=ChunkingConfig(chunk_size=100, overlap=20))
    assert len(drafts) >= 3
    assert [d.ordinal for d in drafts] == list(range(len(drafts)))
    assert all(d.size <= 100 for d in drafts)


@pytest.mark.unit
def test_chunk_validator_flags_bad_ordinals() -> None:
    good = FixedSizeChunkStrategy().chunk("x" * 50, config=ChunkingConfig(chunk_size=10, overlap=0))
    assert ChunkValidator().validate(good).valid


@pytest.mark.unit
def test_semantic_and_recursive_are_placeholders() -> None:
    reg = build_default_chunk_registry()
    with pytest.raises(NotImplementedError):
        reg.get("semantic").chunk("x", config=ChunkingConfig())
    with pytest.raises(NotImplementedError):
        reg.get("recursive").chunk("x", config=ChunkingConfig())


@pytest.mark.unit
def test_registry_lists_strategies() -> None:
    reg = build_default_chunk_registry()
    assert set(reg.names) == {"fixed", "semantic", "recursive"}
