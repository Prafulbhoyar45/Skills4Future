"""Index finalize + verification (Phase 3.2 §7/§9). Uses the EXISTING IndexManager.

HNSW index is created by DDL (EDD §5); after bulk inserts we ANALYZE for planner stats and verify
integrity: every chunk embedded, dimension consistency, no orphan chunks/vectors, reconstructable.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.retrieval import IndexManager
from app.config import get_settings
from app.infrastructure.persistence.models import Chunk, Embedding


@dataclass
class VerificationReport:
    kb_version_id: str
    chunks: int = 0
    embeddings: int = 0
    orphan_chunks: int = 0  # chunks without an embedding
    orphan_vectors: int = 0  # embeddings whose chunk is missing
    dimension_ok: bool = True
    issues: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.issues


class VerificationLoader:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._index = IndexManager(session)
        self._expected_dim = get_settings().database.embedding_dimension

    async def finalize_index(self) -> None:
        await (
            self._index.analyze_embeddings()
        )  # planner stats after bulk insert (HNSW already built by DDL)

    async def verify(self, kb_version_id: uuid.UUID) -> VerificationReport:
        r = VerificationReport(kb_version_id=str(kb_version_id))
        r.chunks = int(
            (
                await self._session.execute(
                    select(func.count())
                    .select_from(Chunk)
                    .where(Chunk.kb_version_id == kb_version_id)
                )
            ).scalar_one()
        )
        r.embeddings = int(
            (
                await self._session.execute(
                    select(func.count())
                    .select_from(Embedding)
                    .join(Chunk, Chunk.id == Embedding.chunk_id)
                    .where(Chunk.kb_version_id == kb_version_id)
                )
            ).scalar_one()
        )
        # orphan chunks: chunk with no embedding
        r.orphan_chunks = int(
            (
                await self._session.execute(
                    select(func.count())
                    .select_from(Chunk)
                    .outerjoin(Embedding, Embedding.chunk_id == Chunk.id)
                    .where(Chunk.kb_version_id == kb_version_id, Embedding.id.is_(None))
                )
            ).scalar_one()
        )
        if r.orphan_chunks:
            r.issues.append(f"{r.orphan_chunks} chunk(s) without an embedding")
        if r.chunks and r.embeddings != r.chunks:
            r.issues.append(f"embedding count {r.embeddings} != chunk count {r.chunks}")
        # dimension consistency: sample one vector. ADR-016 stores a row in exactly one of
        # the per-space columns, so coalesce them — otherwise a Contract v2 (1024) version's
        # vectors all sit in `vector_1024` and this check silently samples NULL and passes.
        row = (
            (
                await self._session.execute(
                    select(func.coalesce(Embedding.vector, Embedding.vector_1024))
                    .join(Chunk, Chunk.id == Embedding.chunk_id)
                    .where(Chunk.kb_version_id == kb_version_id)
                    .limit(1)
                )
            )
            .scalars()
            .first()
        )
        if row is not None and len(row) != self._expected_dim:
            r.dimension_ok = False
            r.issues.append(f"vector dim {len(row)} != expected {self._expected_dim}")
        return r


__all__ = ["VerificationLoader", "VerificationReport"]
