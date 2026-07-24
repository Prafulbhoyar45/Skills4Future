"""ChunkRepository foundation (LLD §4, EDD E16).

Foundation only: persist/list chunk *structures*. **No embeddings, no vector search**
(those are the AI phase). Chunks are prepared by the chunking framework and stored here
for later embedding.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.persistence.models import Chunk
from app.infrastructure.persistence.repositories.base import BaseRepository


class ChunkRepository(BaseRepository[Chunk]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Chunk)

    async def list_by_document(self, document_id: uuid.UUID) -> Sequence[Chunk]:
        stmt = select(Chunk).where(Chunk.document_id == document_id).order_by(Chunk.ordinal)
        return list((await self._session.execute(stmt)).scalars().all())

    async def list_by_kb_version(self, kb_version_id: uuid.UUID) -> Sequence[Chunk]:
        stmt = select(Chunk).where(Chunk.kb_version_id == kb_version_id).order_by(Chunk.ordinal)
        return list((await self._session.execute(stmt)).scalars().all())

    def add_many(self, chunks: Sequence[Chunk]) -> Sequence[Chunk]:
        """Persist prepared chunk structures (no embedding involved)."""
        return self.add_all(chunks)
