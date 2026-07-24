"""pgvector vector store adapter (EDD §5).

Executes filtered ANN search: applies the role/language/lifecycle/version pre-filter in
the WHERE clause, THEN orders by cosine distance (HNSW index) and limits to top-k. The
pre-filter and ANN are one atomic query — the security + performance invariant of EDD §5.

No search orchestration here — just the store primitive returning scored candidates.
"""

from __future__ import annotations

from dataclasses import replace

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.contracts import RetrievalFilter, RetrievedChunk
from app.ai.retrieval.filters import build_conditions
from app.ai.retrieval.similarity import SimilarityMetric, distance_to_score
from app.infrastructure.persistence.models import Chunk, ChunkMetadata, Embedding


class VectorStore:
    """pgvector-backed similarity search with metadata pre-filtering."""

    def __init__(
        self, session: AsyncSession, *, metric: SimilarityMetric = SimilarityMetric.COSINE
    ) -> None:
        self._session = session
        self._metric = metric

    async def _active_kb_version_id(self):  # type: ignore[no-untyped-def]
        """Resolve the published KB version (``is_active``)."""
        from app.infrastructure.persistence.models.knowledge import KnowledgeBaseVersion

        return (
            (
                await self._session.execute(
                    select(KnowledgeBaseVersion.id).where(KnowledgeBaseVersion.is_active.is_(True))
                )
            )
            .scalars()
            .first()
        )

    async def similarity_search(
        self,
        query_vector: list[float],
        flt: RetrievalFilter,
        *,
        top_k: int,
    ) -> list[RetrievedChunk]:
        # Immutable-version activation (RC3): when the caller does not pin a version, scope the
        # search to the PUBLISHED version. Without this, `is_active` does not gate retrieval and
        # archived versions stay searchable, so publishing a new KB version would have no effect
        # and rollback would be meaningless. Ranking/ANN behaviour is unchanged — only the
        # pre-filter scope. An explicitly supplied kb_version_id still wins (used by diagnostics).
        if flt.kb_version_id is None:
            active = await self._active_kb_version_id()
            if active is not None:
                flt = replace(flt, kb_version_id=active)
        distance = Embedding.vector.cosine_distance(query_vector).label("distance")
        stmt = (
            select(Chunk, ChunkMetadata, distance)
            .join(Embedding, Embedding.chunk_id == Chunk.id)
            .join(ChunkMetadata, ChunkMetadata.chunk_id == Chunk.id)
            .where(*build_conditions(flt))  # PRE-FILTER before ANN (EDD §5)
            .order_by(distance.asc())  # ANN order (HNSW)
            .limit(top_k)
        )
        rows = (await self._session.execute(stmt)).all()
        results: list[RetrievedChunk] = []
        for rank, (chunk, meta, dist) in enumerate(rows):
            results.append(
                RetrievedChunk(
                    chunk_id=chunk.id,
                    document_id=chunk.document_id,
                    kb_version_id=chunk.kb_version_id,
                    content=chunk.content,
                    score=distance_to_score(float(dist), self._metric),
                    language=meta.language,
                    rank=rank,
                )
            )
        return results
