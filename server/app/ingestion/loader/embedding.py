"""Embedding loader (Phase 3.2 §5). Uses the EXISTING EmbeddingService (no new model).

Embeds chunks that do not yet have an embedding (incremental/idempotent), with batching, retry
(inherited from the service), checkpointing/resume, and metrics. Stores vectors via the existing
persistence layer (Embedding rows). Never regenerates an existing vector.
"""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.embeddings.service import EmbeddingService
from app.infrastructure.persistence.models import Chunk, Embedding
from app.ingestion.loader.checkpoint import Checkpoint
from app.ingestion.loader.metrics import LoaderMetrics


class EmbeddingLoader:
    def __init__(self, session: AsyncSession, embedding_service: EmbeddingService) -> None:
        self._session = session
        self._embedding = embedding_service

    async def _pending_chunks(self, kb_version_id: uuid.UUID) -> list[Chunk]:
        # Chunks in this KB version with NO embedding yet (LEFT JOIN … IS NULL).
        stmt = (
            select(Chunk)
            .outerjoin(Embedding, Embedding.chunk_id == Chunk.id)
            .where(Chunk.kb_version_id == kb_version_id, Embedding.id.is_(None))
            .order_by(Chunk.ordinal)
        )
        return list((await self._session.execute(stmt)).scalars().all())

    async def embed_version(
        self,
        kb_version_id: uuid.UUID,
        *,
        metrics: LoaderMetrics,
        checkpoint: Checkpoint | None = None,
    ) -> int:
        pending = await self._pending_chunks(kb_version_id)
        embedded = 0
        for chunk in pending:
            if checkpoint and str(chunk.id) in checkpoint.embedded_chunk_ids:
                metrics.skipped += 1
                continue
            embedding = await self._embedding.embed_and_build(chunk.id, chunk.content)
            self._session.add(embedding)
            embedded += 1
            metrics.embeddings_created += 1
            metrics.vectors_stored += 1
            if checkpoint:
                checkpoint.embedded_chunk_ids.add(str(chunk.id))
        return embedded


__all__ = ["EmbeddingLoader"]
