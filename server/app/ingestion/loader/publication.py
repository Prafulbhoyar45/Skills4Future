"""Knowledge publication (Phase 3.2 §8). Activates an immutable KB version; archives the prior.

Gated: publishes ONLY when all documents are approved, embeddings generated, and vectors verified
with no failures. Mutates only the ``is_active`` flag (the single mutable field on an otherwise
immutable KnowledgeBaseVersion — EDD §6); it never rewrites content. The AI Runtime retrieves the
newly-active version with no code changes.
"""

from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.persistence.enums import AuditEventType
from app.infrastructure.persistence.models import AuditLog
from app.ingestion.loader.verification import VerificationReport
from app.knowledge.repositories import KnowledgeRepository
from app.logging.context import correlation_id_var


class PublicationBlocked(Exception):  # noqa: N818 - public raised name; renaming breaks callers
    """Raised when publication preconditions are not met."""


class PublicationLoader:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._kb = KnowledgeRepository(session)

    async def publish(
        self,
        kb_version_id: uuid.UUID,
        *,
        verification: VerificationReport,
        approved_documents: int,
        total_documents: int,
    ) -> None:
        if not verification.ok:
            raise PublicationBlocked(f"verification failed: {verification.issues}")
        if total_documents and approved_documents < total_documents:
            raise PublicationBlocked(
                f"not all documents approved ({approved_documents}/{total_documents})"
            )
        if verification.chunks == 0 or verification.embeddings == 0:
            raise PublicationBlocked("no chunks/embeddings to publish")

        # ADR-015: stamp the version's embedding space from the vectors actually written,
        # so the runtime guard can verify runtime-vs-KB compatibility. Derived from the
        # stored embeddings (not from config) so it cannot disagree with them. Previously
        # only the custom KB-build script recorded this; the ingestion publish path left the
        # columns NULL, which made a bootstrapped KB unservable (guard rejects a space-less
        # version).
        await self._stamp_embedding_space(kb_version_id)

        versions = await self._kb.list_versions()
        archived = 0
        for v in versions:
            was_active = v.is_active
            v.is_active = v.id == kb_version_id  # activate target, archive all others
            if was_active and v.id != kb_version_id:
                archived += 1

        self._session.add(
            AuditLog(
                event_type=AuditEventType.ADMIN_ACTION,
                event="knowledge.version.published",
                correlation_id=correlation_id_var.get(),
                payload={
                    "kb_version_id": str(kb_version_id),
                    "documents": total_documents,
                    "chunks": verification.chunks,
                    "embeddings": verification.embeddings,
                    "archived_previous": archived,
                },
            )
        )

    async def _stamp_embedding_space(self, kb_version_id: uuid.UUID) -> None:
        """Record the version's embedding space (ADR-015), derived from its stored vectors."""
        from datetime import UTC, datetime

        from sqlalchemy import func, select

        from app.ai.embeddings.space import (
            EmbeddingSpace,
            runtime_embedding_space,
        )
        from app.infrastructure.persistence.models import Chunk, Embedding

        # Dimension comes from the vectors themselves; provider/model/metric/normalization
        # from the runtime that produced them (they are the process that just embedded).
        dim = (
            await self._session.execute(
                select(
                    func.coalesce(
                        func.vector_dims(Embedding.vector),
                        func.vector_dims(Embedding.vector_1024),
                    )
                )
                .join(Chunk, Chunk.id == Embedding.chunk_id)
                .where(Chunk.kb_version_id == kb_version_id)
                .limit(1)
            )
        ).scalar_one_or_none()
        if dim is None:
            return  # no embeddings — publication is already blocked upstream

        runtime = runtime_embedding_space()
        space = EmbeddingSpace(
            provider=runtime.provider,
            model=runtime.model,
            dimension=int(dim),
            metric=runtime.metric,
            normalization=runtime.normalization,
        )
        version = next((v for v in await self._kb.list_versions() if v.id == kb_version_id), None)
        if version is None:
            return
        version.embedding_provider = space.provider
        version.embedding_model = space.model
        version.embedding_dimension = space.dimension
        version.distance_metric = space.metric.value
        version.normalization = space.normalization.value
        version.embedding_schema_version = space.schema_version
        version.embedding_space_id = space.space_id
        version.embedding_created_at = datetime.now(UTC)


__all__ = ["PublicationBlocked", "PublicationLoader"]
