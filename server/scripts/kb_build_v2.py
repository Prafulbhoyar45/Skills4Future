"""Build + publish Knowledge Base Version 2 (RC3 TASKS 3-5).

Immutable versioning: KB v1 is NEVER modified. A new KB version is created, the clean publication
set is linked and approved, chunks/embeddings/vectors are rebuilt for the NEW version only, the
result is verified, then activated. Rollback = re-activate the previous version.

Reuses the frozen services (VersionManager, ApprovalService, ChunkLoader, EmbeddingLoader,
VerificationLoader, PublicationLoader). No new chunking/embedding/retrieval logic.
"""

from __future__ import annotations

import asyncio
import json
import sys
from dataclasses import dataclass
from pathlib import Path

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from sqlalchemy import select

from app.ai.embeddings.service import EmbeddingService
from app.ai.providers import build_embedding_adapter
from app.config import get_settings
from app.infrastructure.persistence.engine import get_sessionmaker
from app.infrastructure.persistence.enums import (
    KnowledgeLifecycleState,
    ProviderType,
)
from app.infrastructure.persistence.models import Chunk, Document, DocumentVersion
from app.infrastructure.persistence.models.knowledge import KnowledgeBaseVersion
from app.ingestion.loader.chunking import ChunkLoader
from app.ingestion.loader.embedding import EmbeddingLoader
from app.ingestion.loader.metrics import LoaderMetrics
from app.ingestion.loader.publication import PublicationLoader
from app.ingestion.loader.verification import VerificationLoader
from app.knowledge.versioning import VersionManager

BLOB_STORE = Path(".knowledge-store")

# --- Clean publication policy (documented in KB_V2_REPORT.md) -------------------------------
# 1. true semantic duplicates (>= 0.90 document similarity)  -> excluded
# 2. quarantined source documents                            -> excluded
# 3. image-only PDFs                                         -> never ingested (excluded upstream)
# 4. PDF re-captures of pages already covered canonically by the website crawl -> excluded
#    (topic canonicalisation: one canonical source per subject)
# 5. PDF documents carrying UNIQUE knowledge                 -> KEPT
PDF_RECAPTURES_EXCLUDED = {
    "Skills4Future Homepage Overview",
    "Skills4Future Capstone Project Stories",
    "Skills4Future Impact Stories",
    "Skills4Future Program Partners",
    "Internship 1",
    "Internship 3",
}
QUARANTINED = {"Internship 2"}
PDF_UNIQUE_KEPT = {"Student Development Program", "Faculty Development Program (Part 2)"}


@dataclass
class Entry:
    """Minimal ManifestEntry-compatible view (ChunkLoader needs markdown/language/category)."""

    markdown: str
    language: str = "en"
    category: str = "program"


def blob_text(storage_ref: str) -> str:
    digest = storage_ref.replace("local://", "")
    path = BLOB_STORE / digest[:2] / digest
    return path.read_text(encoding="utf-8", errors="ignore") if path.exists() else ""


async def main() -> None:
    settings = get_settings()
    sm = get_sessionmaker()

    async with sm() as session:
        v1 = (
            await session.execute(
                select(KnowledgeBaseVersion).where(KnowledgeBaseVersion.is_active.is_(True))
            )
        ).scalar_one()
        rows = (
            await session.execute(
                select(Document.id, Document.title, Document.storage_ref)
                .join(Chunk, Chunk.document_id == Document.id)
                .where(Chunk.kb_version_id == v1.id)
                .distinct()
            )
        ).all()
        v1_docs = int(
            (
                await session.execute(
                    select(Chunk.document_id).where(Chunk.kb_version_id == v1.id).distinct()
                )
            )
            .scalars()
            .all()
            .__len__()
        )
        v1_chunks = len(
            (await session.execute(select(Chunk.id).where(Chunk.kb_version_id == v1.id)))
            .scalars()
            .all()
        )

    analysis = json.loads(Path("kb_duplicate_analysis.json").read_text(encoding="utf-8"))
    true_dupe_ids = {e["id"] for e in analysis["exclude"] if e["reason"] == "semantic duplicate"}

    keep, excluded = [], []
    for doc_id, title, ref in rows:
        if str(doc_id) in true_dupe_ids:
            excluded.append((title, "semantic duplicate (>=0.90)"))
            continue
        if title in QUARANTINED:
            excluded.append((title, "quarantined"))
            continue
        if title in PDF_RECAPTURES_EXCLUDED:
            excluded.append((title, "PDF re-capture of canonical website page"))
            continue
        keep.append((doc_id, title, ref))

    print(
        f"KB v1 (preserved): version_number={v1.version_number} docs={v1_docs} chunks={v1_chunks}"
    )
    print(f"\nCLEAN SET: keep={len(keep)}  excluded={len(excluded)}")
    for t, why in sorted(excluded):
        print(f"  EXCLUDE  {t[:52]:52} ({why})")

    # ---- create KB v2 + link/approve the clean set ----
    async with sm() as session:
        v2 = await VersionManager(session).create_kb_version(notes="RC3: clean de-duplicated set")
        await session.flush()
        v2_id = v2.id
        for doc_id, _title, _ref in keep:
            session.add(
                DocumentVersion(
                    document_id=doc_id,
                    kb_version_id=v2_id,
                    state=KnowledgeLifecycleState.APPROVED,
                )
            )
        await session.commit()
    print(f"\nKB v2 created: version_number={v2.version_number} id={v2_id}")

    # ---- chunk + embed for v2 ONLY ----
    metrics = LoaderMetrics()
    async with sm() as session:
        chunker = ChunkLoader(session)
        created = 0
        for doc_id, title, ref in keep:
            text = blob_text(ref)
            if not text.strip():
                print(f"  WARN no blob content for {title!r} — skipped")
                continue
            created += await chunker.chunk_document(
                document_id=doc_id,
                kb_version_id=v2_id,
                entry=Entry(markdown=text),
            )
        await session.flush()
        print(f"  chunks created for v2: {created}")

        adapter = build_embedding_adapter(ProviderType(settings.ai.embedding_provider))
        service = EmbeddingService(
            adapter,
            model=settings.ai.embedding_model,
            expected_dimension=settings.database.embedding_dimension,
            max_retries=settings.ai.max_retries,
        )
        embedder = EmbeddingLoader(session, service)
        await embedder.embed_version(v2_id, metrics=metrics, checkpoint=None)
        await VerificationLoader(session).finalize_index()
        await session.commit()
    print(
        f"  embeddings={metrics.embeddings_created} vectors={metrics.vectors_stored} "
        f"failures={metrics.failures} retries={metrics.retries}"
    )

    # ---- verify + publish (activates v2; v1 preserved for rollback) ----
    async with sm() as session:
        report = await VerificationLoader(session).verify(v2_id)
        print(
            f"\nVERIFY v2: ok={report.ok} chunks={report.chunks} embeddings={report.embeddings} "
            f"orphans={report.orphan_chunks} dim_ok={report.dimension_ok} issues={report.issues}"
        )
        await PublicationLoader(session).publish(
            v2_id,
            verification=report,
            approved_documents=len(keep),
            total_documents=len(keep),
        )
        await session.commit()

    async with sm() as session:
        active = (
            await session.execute(
                select(KnowledgeBaseVersion.version_number, KnowledgeBaseVersion.id).where(
                    KnowledgeBaseVersion.is_active.is_(True)
                )
            )
        ).all()
        v1_after = len(
            (await session.execute(select(Chunk.id).where(Chunk.kb_version_id == v1.id)))
            .scalars()
            .all()
        )
    print(f"\nACTIVE now: {active}")
    print(f"KB v1 chunks after publish (must be unchanged = {v1_chunks}): {v1_after}")
    # Printed operator hint only - this string is never executed as SQL.
    print(f"ROLLBACK: UPDATE kb_versions SET is_active=(id='{v1.id}');")  # noqa: S608


if __name__ == "__main__":
    asyncio.run(main())
