"""Chunk loader (Phase 3.2 §4). Uses the EXISTING chunking service (no new algorithm).

For each APPROVED document version, chunks its Markdown with the frozen FixedSizeChunkStrategy and
persists Chunk + ChunkMetadata rows (preserving document id, ordinal, language, role scope, KB
version). Idempotent: skips a (document, kb_version) that already has chunks.
"""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.infrastructure.persistence.enums import RoleType
from app.infrastructure.persistence.models import Chunk, ChunkMetadata
from app.ingestion.loader.manifest_reader import ManifestEntry
from app.ingestion.loader.registration import PUBLIC_ROLE_SCOPES
from app.knowledge.chunking import ChunkingConfig, ChunkValidator, FixedSizeChunkStrategy
from app.knowledge.metadata import ChunkMetadataSpec


class ChunkLoader:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        kb = get_settings().knowledge
        self._config = ChunkingConfig(
            chunk_size=kb.default_chunk_size, overlap=kb.default_chunk_overlap
        )
        self._strategy = FixedSizeChunkStrategy()
        self._validator = ChunkValidator()

    async def _has_chunks(self, document_id: uuid.UUID, kb_version_id: uuid.UUID) -> bool:
        stmt = (
            select(func.count())
            .select_from(Chunk)
            .where(Chunk.document_id == document_id, Chunk.kb_version_id == kb_version_id)
        )
        return int((await self._session.execute(stmt)).scalar_one()) > 0

    async def chunk_document(
        self,
        *,
        document_id: uuid.UUID,
        kb_version_id: uuid.UUID,
        entry: ManifestEntry,
        role_scopes: list[RoleType] | None = None,
    ) -> int:
        if await self._has_chunks(document_id, kb_version_id):
            return 0  # idempotent
        spec = ChunkMetadataSpec(
            role_scopes=role_scopes or PUBLIC_ROLE_SCOPES,
            language=entry.language,
            topic=entry.category,
        )
        drafts = self._strategy.chunk(entry.markdown, config=self._config, metadata=spec)
        self._validator.validate(drafts)
        for draft in drafts:
            chunk = Chunk(
                document_id=document_id,
                kb_version_id=kb_version_id,
                ordinal=draft.ordinal,
                content=draft.content,
            )
            self._session.add(chunk)
            await self._session.flush()
            self._session.add(
                ChunkMetadata(
                    chunk_id=chunk.id,
                    role_scopes=list(spec.role_scopes),
                    language=spec.language,
                    topic=spec.topic,
                    tags=list(spec.tags),
                )
            )
        return len(drafts)


__all__ = ["ChunkLoader"]
