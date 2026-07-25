"""Embedding framework (EDD §5). Embeds chunk text; stores via the persistence layer.

Provides the embedding service, an in-process cache, embedding version metadata,
dimension validation, batching, and a retry strategy. Uses the ``EmbeddingProvider`` port
(provider-independent). **No retrieval here** — this only produces + stores vectors.

Dimension is validated against the configured/DDL dimension (EDD §5): a mismatch is a
hard error (mixed dimensions are not allowed in one index).
"""

from __future__ import annotations

import asyncio
import hashlib
import uuid
from dataclasses import dataclass

from app.ai.providers.base import EmbeddingProvider
from app.infrastructure.persistence.models import Embedding
from app.logging import LogChannel, get_logger

_log = get_logger(LogChannel.AI)


@dataclass(frozen=True)
class EmbeddingVersion:
    """Embedding model + version metadata recorded per vector (AIEO §11)."""

    provider: str
    model: str

    @property
    def label(self) -> str:
        return f"{self.provider}:{self.model}"


class EmbeddingCache:
    """Content-addressed in-process cache (avoids re-embedding identical text)."""

    def __init__(self) -> None:
        self._store: dict[str, list[float]] = {}

    @staticmethod
    def _key(text: str, model: str) -> str:
        return hashlib.sha256(f"{model}\x00{text}".encode()).hexdigest()

    def get(self, text: str, model: str) -> list[float] | None:
        return self._store.get(self._key(text, model))

    def put(self, text: str, model: str, vector: list[float]) -> None:
        self._store[self._key(text, model)] = vector


class DimensionMismatchError(Exception):
    """Raised when an embedding's dimension != the configured/DDL dimension (EDD §5)."""


class EmbeddingService:
    def __init__(
        self,
        provider: EmbeddingProvider,
        *,
        model: str,
        expected_dimension: int,
        batch_size: int = 64,
        max_retries: int = 3,
        cache: EmbeddingCache | None = None,
    ) -> None:
        self._provider = provider
        self._model = model
        self._expected_dim = expected_dimension
        self._batch_size = batch_size
        self._max_retries = max_retries
        self._cache = cache or EmbeddingCache()

    @property
    def version(self) -> EmbeddingVersion:
        return EmbeddingVersion(provider=self._provider.provider_type.value, model=self._model)

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Embed with cache + batching + retry + dimension validation."""
        results: list[list[float] | None] = [self._cache.get(t, self._model) for t in texts]
        pending = [(i, t) for i, (t, r) in enumerate(zip(texts, results, strict=True)) if r is None]

        for start in range(0, len(pending), self._batch_size):
            batch = pending[start : start + self._batch_size]
            vectors = await self._embed_with_retry([t for _, t in batch])
            for (idx, text), vector in zip(batch, vectors, strict=True):
                self._validate_dimension(vector)
                self._cache.put(text, self._model, vector)
                results[idx] = vector
        return [r for r in results if r is not None]

    async def embed_and_build(self, chunk_id: uuid.UUID, text: str) -> Embedding:
        """Produce a persistence ``Embedding`` row for a chunk (stored by the caller/UoW).

        Storing uses the existing persistence layer (EDD §5); this does NOT commit.
        """
        [vector] = await self.embed_texts([text])
        # ADR-016: each embedding space has its own column (1536 → `vector`, 1024 →
        # `vector_1024`). The retrieval side already routes by width via
        # `vector_column_for`; the write side must match, or a 1024-dim model's vectors are
        # rejected by the 1536-dim `vector` column. Set exactly the per-space column for
        # this dimension (the CHECK constraint requires exactly one populated).
        from app.ai.embeddings.space import vector_column_for

        column = vector_column_for(len(vector))
        return Embedding(
            chunk_id=chunk_id,
            embed_model_version=self.version.label,
            **{column: vector},
        )

    def _validate_dimension(self, vector: list[float]) -> None:
        if len(vector) != self._expected_dim:
            raise DimensionMismatchError(
                f"embedding dim {len(vector)} != expected {self._expected_dim}"
            )

    async def _embed_with_retry(self, texts: list[str]) -> list[list[float]]:
        attempt = 0
        while True:
            attempt += 1
            try:
                return await self._provider.embed(texts, model=self._model)
            except Exception:
                if attempt >= self._max_retries:
                    _log.error("ai.embedding.failed", extra={"event": "ai.embedding.failed"})
                    raise
                await asyncio.sleep(min(0.5 * 2 ** (attempt - 1), 5.0))
