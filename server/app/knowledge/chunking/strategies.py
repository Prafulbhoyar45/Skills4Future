"""Chunk strategies (EDD §5).

* :class:`FixedSizeChunkStrategy` — a working, deterministic reference implementation
  (character window + overlap). Non-AI; no embeddings.
* :class:`SemanticChunkStrategy` / :class:`RecursiveChunkStrategy` — PLACEHOLDERS. Their
  final tuning depends on the embedding model (TBC OI-8) and lives with the AI phase;
  they raise ``NotImplementedError`` so accidental use fails loudly.
"""

from __future__ import annotations

from app.knowledge.chunking.base import (
    ChunkDraft,
    ChunkingConfig,
    ChunkStrategy,
)
from app.knowledge.metadata.schemas import ChunkMetadataSpec


class FixedSizeChunkStrategy(ChunkStrategy):
    """Fixed-size character window with overlap. Deterministic; no embeddings."""

    name = "fixed"

    def chunk(
        self,
        text: str,
        *,
        config: ChunkingConfig,
        metadata: ChunkMetadataSpec | None = None,
    ) -> list[ChunkDraft]:
        meta = metadata or ChunkMetadataSpec()
        size = max(1, config.chunk_size)
        overlap = min(max(0, config.overlap), size - 1)
        step = size - overlap

        drafts: list[ChunkDraft] = []
        ordinal = 0
        start = 0
        n = len(text)
        while start < n:
            piece = text[start : start + size].strip()
            if piece:
                drafts.append(ChunkDraft(ordinal=ordinal, content=piece, metadata=meta))
                ordinal += 1
            start += step
        return drafts


class SemanticChunkStrategy(ChunkStrategy):
    """PLACEHOLDER — semantic boundary chunking (needs embedding model, AI phase)."""

    name = "semantic"

    def chunk(self, text, *, config, metadata=None):  # type: ignore[no-untyped-def]  # noqa: ARG002
        raise NotImplementedError("Semantic chunking is implemented in the AI phase (needs embeddings)")


class RecursiveChunkStrategy(ChunkStrategy):
    """PLACEHOLDER — recursive structure-aware chunking (finalized in the AI phase)."""

    name = "recursive"

    def chunk(self, text, *, config, metadata=None):  # type: ignore[no-untyped-def]  # noqa: ARG002
        raise NotImplementedError("Recursive chunking is finalized in the AI phase")
