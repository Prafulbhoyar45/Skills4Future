"""Embedding framework (EDD §5). Produces + stores vectors; no retrieval."""

from app.ai.embeddings.service import (
    DimensionMismatchError,
    EmbeddingCache,
    EmbeddingService,
    EmbeddingVersion,
)

__all__ = [
    "DimensionMismatchError",
    "EmbeddingCache",
    "EmbeddingService",
    "EmbeddingVersion",
]
