"""pgvector vector store adapter (EDD §5).

Executes filtered ANN search: applies the role/language/lifecycle/version pre-filter in
the WHERE clause, THEN orders by cosine distance (HNSW index) and limits to top-k. The
pre-filter and ANN are one atomic query — the security + performance invariant of EDD §5.

No search orchestration here — just the store primitive returning scored candidates.
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.contracts import RetrievalFilter, RetrievedChunk
from app.ai.retrieval.filters import build_conditions
from app.ai.retrieval.similarity import SimilarityMetric, distance_to_score
from app.infrastructure.persistence.models import Chunk, ChunkMetadata, Embedding


class VectorStore:
    """pgvector-backed similarity search with metadata pre-filtering."""

    def __init__(self, session: AsyncSession, *, metric: SimilarityMetric = SimilarityMetric.COSINE) -> None:
        self._session = session
        self._metric = metric

    async def similarity_search(
        self,
        query_vector: list[float],
        flt: RetrievalFilter,
        *,
        top_k: int,
    ) -> list[RetrievedChunk]:
        distance = Embedding.vector.cosine_distance(query_vector).label("distance")
        stmt = (
            select(Chunk, ChunkMetadata, distance)
            .join(Embedding, Embedding.chunk_id == Chunk.id)
            .join(ChunkMetadata, ChunkMetadata.chunk_id == Chunk.id)
            .where(*build_conditions(flt))       # PRE-FILTER before ANN (EDD §5)
            .order_by(distance.asc())            # ANN order (HNSW)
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
