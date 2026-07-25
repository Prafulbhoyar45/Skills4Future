"""Loader orchestrator (Phase 3.2). Wires the staged pipeline over the EXISTING services.

Each stage opens a session (unit of work), calls the frozen platform services, commits, and
persists a checkpoint so the next CLI command resumes. NOTHING is re-implemented here — this is
pure orchestration + observability. Requires a live database + embedding provider (DB-gated).
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from app.ai.embeddings.service import EmbeddingService
from app.ai.providers import build_embedding_adapter
from app.config import get_settings
from app.infrastructure.persistence.enums import ProviderType
from app.ingestion.loader import LOADER_VERSION
from app.ingestion.loader.approval import ApprovalLoader
from app.ingestion.loader.checkpoint import Checkpoint, CheckpointStore
from app.ingestion.loader.chunking import ChunkLoader
from app.ingestion.loader.embedding import EmbeddingLoader
from app.ingestion.loader.manifest_reader import ManifestEntry, read_manifest
from app.ingestion.loader.metrics import LoaderMetrics
from app.ingestion.loader.publication import PublicationLoader
from app.ingestion.loader.registration import RegistrationLoader
from app.ingestion.loader.verification import VerificationLoader
from app.ingestion.logging import get_ingestion_logger
from app.knowledge.repositories import DocumentRepository
from app.knowledge.storage.checksum import sha256_bytes
from app.knowledge.versioning import VersionManager

_log = get_ingestion_logger()


@dataclass
class LoaderReport:
    stage: str
    kb_version_id: str | None = None
    metrics: LoaderMetrics = field(default_factory=LoaderMetrics)
    details: dict = field(default_factory=dict)


class KnowledgeLoader:
    """Orchestrates register → approve → embed → verify → publish over existing services."""

    def __init__(
        self, store_dir: str, connector_id: str, *, owner_id: uuid.UUID | None = None
    ) -> None:
        self._store = store_dir
        self._connector_id = connector_id
        self._owner_id = owner_id
        self._sessionmaker = None  # lazy (avoids DB engine import until run)
        self._checkpoints = CheckpointStore(
            Path(store_dir) / "_loader" / f"{_safe(connector_id)}.json"
        )

    # ---- helpers ----
    def _sm(self):  # type: ignore[no-untyped-def]
        if self._sessionmaker is None:
            from app.infrastructure.persistence.engine import get_sessionmaker

            self._sessionmaker = get_sessionmaker()
        return self._sessionmaker

    def _embedding_service(self) -> EmbeddingService:
        # ADR-015 TASK 8: the loader embeds a whole corpus, which is precisely the volume
        # that exhausted the serving quota on 2026-07-24. Enforced here, at the point the
        # embedder is constructed, so every caller is covered — not only the scripts that
        # remembered to ask.
        from app.ai.embeddings.workload_governance import (
            BulkWorkload,
            require_non_production_credentials,
        )

        require_non_production_credentials(BulkWorkload.MASS_EMBEDDING)
        s = get_settings()
        provider = build_embedding_adapter(ProviderType(s.ai.embedding_provider))
        return EmbeddingService(
            provider,
            model=s.ai.embedding_model,
            expected_dimension=s.database.embedding_dimension,
            max_retries=s.ai.max_retries,
        )

    def _load_entries(self) -> list[ManifestEntry]:
        result = read_manifest(self._store, self._connector_id)
        if not result.valid:
            raise ValueError(f"invalid manifest bundles rejected: {result.rejected}")
        return result.entries

    async def _document_id_for(self, session, entry: ManifestEntry) -> uuid.UUID | None:  # type: ignore[no-untyped-def]
        ref = f"local://{sha256_bytes(entry.markdown.encode('utf-8'))}"
        doc = await DocumentRepository(session).find_by_storage_ref(ref)
        return doc.id if doc else None

    # ---- stages ----
    async def register(self) -> LoaderReport:
        report = LoaderReport(stage="register")
        async with self._sm()() as session:
            kb = await VersionManager(session).create_kb_version(
                notes=f"ingestion:{self._connector_id}"
            )
            await session.flush()
            entries = self._load_entries()
            outcomes = await RegistrationLoader(session).register(entries, owner_id=self._owner_id)
            await session.commit()

        for o in outcomes:
            if o.status == "registered":
                report.metrics.documents_registered += 1
            elif o.status == "duplicate":
                report.metrics.documents_duplicate += 1
            else:
                report.metrics.documents_rejected += 1
        report.kb_version_id = str(kb.id)
        self._checkpoints.save(
            Checkpoint(
                job_id=f"load-{uuid.uuid4().hex[:8]}",
                connector_id=self._connector_id,
                kb_version_id=str(kb.id),
                stage="registered",
                processed_document_ids={o.entry.document_id for o in outcomes},
            )
        )
        _log.info(
            "loader.register",
            extra={
                "event": "loader.register",
                "kb_version": str(kb.id),
                "registered": report.metrics.documents_registered,
            },
        )
        return report

    def _require_version(self) -> uuid.UUID:
        cp = self._checkpoints.load()
        if cp is None or cp.kb_version_id is None:
            raise RuntimeError("no checkpoint — run 'register' first")
        return uuid.UUID(cp.kb_version_id)

    async def approve(self) -> LoaderReport:
        kb_id = self._require_version()
        report = LoaderReport(stage="approve", kb_version_id=str(kb_id))
        async with self._sm()() as session:
            report.metrics.documents_approved = await ApprovalLoader(session).approve_for_version(
                kb_id, actor_id=self._owner_id
            )
            await session.commit()
        return report

    async def embed(self) -> LoaderReport:
        """Chunk approved documents + generate embeddings + finalize the index."""
        kb_id = self._require_version()
        report = LoaderReport(stage="embed", kb_version_id=str(kb_id))
        start = time.perf_counter()
        cp = self._checkpoints.load()
        entries = self._load_entries()
        async with self._sm()() as session:
            chunker = ChunkLoader(session)
            for entry in entries:
                document_id = await self._document_id_for(session, entry)
                if document_id is None:
                    report.metrics.skipped += 1
                    continue
                report.metrics.chunks_created += await chunker.chunk_document(
                    document_id=document_id, kb_version_id=kb_id, entry=entry
                )
            await session.flush()
            embedder = EmbeddingLoader(session, self._embedding_service())
            await embedder.embed_version(kb_id, metrics=report.metrics, checkpoint=cp)
            await VerificationLoader(session).finalize_index()
            await session.commit()
        if cp:
            cp.stage = "embedded"
            self._checkpoints.save(cp)
        report.metrics.duration_seconds = time.perf_counter() - start
        _log.info(
            "loader.embed",
            extra={
                "event": "loader.embed",
                "kb_version": str(kb_id),
                "chunks": report.metrics.chunks_created,
                "embeddings": report.metrics.embeddings_created,
            },
        )
        return report

    async def verify(self) -> LoaderReport:
        kb_id = self._require_version()
        report = LoaderReport(stage="verify", kb_version_id=str(kb_id))
        async with self._sm()() as session:
            v = await VerificationLoader(session).verify(kb_id)
        report.details = {
            "ok": v.ok,
            "chunks": v.chunks,
            "embeddings": v.embeddings,
            "orphan_chunks": v.orphan_chunks,
            "dimension_ok": v.dimension_ok,
            "issues": v.issues,
        }
        return report

    async def publish(self) -> LoaderReport:
        kb_id = self._require_version()
        report = LoaderReport(stage="publish", kb_version_id=str(kb_id))
        async with self._sm()() as session:
            verification = await VerificationLoader(session).verify(kb_id)
            approval = ApprovalLoader(session)
            approved = await approval.count_approved(kb_id)
            entries = self._load_entries()
            await PublicationLoader(session).publish(
                kb_id,
                verification=verification,
                approved_documents=approved,
                total_documents=len(entries),
            )
            await session.commit()
        report.details = {
            "published": True,
            "approved": approved,
            "chunks": verification.chunks,
            "embeddings": verification.embeddings,
        }
        _log.info("loader.publish", extra={"event": "loader.publish", "kb_version": str(kb_id)})
        return report


def _safe(name: str) -> str:
    import re

    return re.sub(r"[^a-zA-Z0-9._-]", "_", name)


__all__ = ["LOADER_VERSION", "KnowledgeLoader", "LoaderReport"]
