"""Phase 3.2 loader tests. Offline (manifest/incremental/checkpoint) + DB-guarded full pipeline.

Reuses the Phase 3.1 pipeline to produce a real store, then drives the EXISTING platform services
via the loader. No re-implementation is tested — only orchestration + integrity.
"""

from __future__ import annotations

import os
from collections.abc import AsyncIterator
from dataclasses import replace
from pathlib import Path

import pytest
import pytest_asyncio


# ---- helper: produce a Phase 3.1 store (consumed read-only) ----
def _build_store(tmp_path: Path) -> tuple[str, str]:
    from app.ingestion.config import DEFAULT_CONFIG, IngestionConfig
    from app.ingestion.connectors.website import WebsiteConnector
    from app.ingestion.pipeline import IngestionPipeline

    root = "https://skills4future.in"

    def pg(t, b, c):
        return (
            f'<html lang="en"><head><title>{t}</title><link rel="canonical" href="{c}"/></head>'
            f'<body><header><nav><a href="/">Home</a></nav></header><main>{b}</main>'
            f"<footer>© 2026 all rights reserved</footer></body></html>"
        )

    pages = {
        f"{root}/": pg(
            "Home",
            "<h1>Home</h1>"
            "<p>The Skills4Future program prepares learners for future ready careers with "
            "industry aligned training certification and mentorship support offered.</p>"
            "<p><a href='/faq'>FAQ</a></p>",
            f"{root}/",
        ),
        f"{root}/faq": pg(
            "FAQ",
            "<h1>FAQ</h1><h2>Cost?</h2>"
            "<p>The Skills4Future program is fully funded for all eligible students in "
            "the region and provides certification and mentorship throughout the training "
            "period.</p>",
            f"{root}/faq",
        ),
    }

    def fetch(u):
        h = pages.get(u) or pages.get(u.rstrip("/")) or pages.get(u + "/")
        if h is None:
            raise OSError("404")
        return h, 200, None

    store = str(tmp_path / "store")
    cfg = IngestionConfig(
        crawl=replace(DEFAULT_CONFIG.crawl, max_pages=20),
        validation=DEFAULT_CONFIG.validation,
        storage=replace(DEFAULT_CONFIG.storage, output_dir=store),
    )
    IngestionPipeline(WebsiteConnector(cfg, fetch=fetch), cfg).run()
    return store, "website:skills4future.in"


# ---- offline tests ----
@pytest.mark.unit
def test_manifest_reader_validates_and_rejects_tamper(tmp_path) -> None:  # type: ignore[no-untyped-def]
    from app.ingestion.loader.manifest_reader import read_manifest

    store, connector = _build_store(tmp_path)
    res = read_manifest(store, connector)
    assert res.valid and len(res.entries) == 2

    # Tamper one content.md → checksum mismatch → rejected.
    bundle = res.entries[0].bundle_dir / "content.md"
    bundle.write_text(bundle.read_text(encoding="utf-8") + "\nTAMPERED", encoding="utf-8")
    res2 = read_manifest(store, connector)
    assert not res2.valid and any("checksum" in r["error"] for r in res2.rejected)


@pytest.mark.unit
def test_incremental_change_detection(tmp_path) -> None:  # type: ignore[no-untyped-def]
    from app.ingestion.loader.incremental import detect_changes
    from app.ingestion.loader.manifest_reader import read_manifest

    entries = read_manifest(*_build_store(tmp_path)).entries
    prior = {e.canonical_url: e.normalized_checksum for e in entries}
    assert len(detect_changes(entries, prior).unchanged) == len(entries)  # nothing to re-index

    prior_missing_first = {k: v for i, (k, v) in enumerate(prior.items()) if i > 0}
    prior_missing_first["https://skills4future.in/gone"] = "x"
    cs = detect_changes(entries, prior_missing_first)
    assert len(cs.new) == 1 and len(cs.deleted_urls) == 1

    changed_prior = dict(prior)
    first = entries[0].canonical_url
    changed_prior[first] = "different-checksum"
    assert len(detect_changes(entries, changed_prior).changed) == 1


@pytest.mark.unit
def test_checkpoint_roundtrip(tmp_path) -> None:  # type: ignore[no-untyped-def]
    from app.ingestion.loader.checkpoint import Checkpoint, CheckpointStore

    store = CheckpointStore(tmp_path / "cp.json")
    cp = Checkpoint(
        job_id="j1",
        connector_id="c",
        kb_version_id="kb1",
        stage="registered",
        embedded_chunk_ids={"a", "b"},
    )
    store.save(cp)
    loaded = store.load()
    assert (
        loaded is not None
        and loaded.kb_version_id == "kb1"
        and loaded.embedded_chunk_ids == {"a", "b"}
    )


# ---- DB-guarded full pipeline ----
@pytest_asyncio.fixture
async def db_session() -> AsyncIterator[object]:
    if os.getenv("S4F_RUN_DB_TESTS", "false").lower() != "true":
        pytest.skip("DB tests disabled (set S4F_RUN_DB_TESTS=true)")
    from sqlalchemy import text
    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

    from app.config import get_settings
    from app.infrastructure.persistence.models import Base

    engine = create_async_engine(get_settings().database.dsn(driver="psycopg"))
    async with engine.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        await conn.run_sync(Base.metadata.create_all)
    try:
        async with async_sessionmaker(engine, expire_on_commit=False)() as session:
            yield session
    finally:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
        await engine.dispose()


@pytest.mark.db
async def test_full_load_register_approve_embed_verify_publish(db_session, tmp_path) -> None:  # type: ignore[no-untyped-def]
    """register → approve → chunk → embed → verify → publish, all via existing services."""
    from app.ai.embeddings.service import EmbeddingService
    from app.ai.providers import MockEmbeddingProvider
    from app.config import get_settings
    from app.ingestion.loader.approval import ApprovalLoader
    from app.ingestion.loader.chunking import ChunkLoader
    from app.ingestion.loader.embedding import EmbeddingLoader
    from app.ingestion.loader.manifest_reader import read_manifest
    from app.ingestion.loader.metrics import LoaderMetrics
    from app.ingestion.loader.publication import PublicationLoader
    from app.ingestion.loader.registration import RegistrationLoader
    from app.ingestion.loader.verification import VerificationLoader
    from app.knowledge.repositories import DocumentRepository
    from app.knowledge.storage.checksum import sha256_bytes
    from app.knowledge.versioning import VersionManager

    dim = get_settings().database.embedding_dimension
    entries = read_manifest(*_build_store(tmp_path)).entries
    assert entries

    # 1) KB version + register (existing DocumentRegistrationService)
    kb = await VersionManager(db_session).create_kb_version(notes="test")
    await db_session.flush()
    outcomes = await RegistrationLoader(db_session).register(entries)
    assert all(o.status == "registered" for o in outcomes)

    # 2) approve (existing ApprovalService)
    approved = await ApprovalLoader(db_session).approve_for_version(kb.id)
    assert approved == len(entries)

    # 3) chunk (existing chunking service) + 4) embed (existing EmbeddingService, dim-matched mock)
    chunker = ChunkLoader(db_session)
    for e in entries:
        doc = await DocumentRepository(db_session).find_by_storage_ref(
            f"local://{sha256_bytes(e.markdown.encode())}"
        )
        await chunker.chunk_document(document_id=doc.id, kb_version_id=kb.id, entry=e)
    await db_session.flush()
    svc = EmbeddingService(MockEmbeddingProvider(dim=dim), model="mock", expected_dimension=dim)
    metrics = LoaderMetrics()
    await EmbeddingLoader(db_session, svc).embed_version(kb.id, metrics=metrics)
    await db_session.flush()

    # 5) verify: no orphans, dims consistent
    report = await VerificationLoader(db_session).verify(kb.id)
    assert report.ok and report.chunks == report.embeddings and report.orphan_chunks == 0

    # 6) publish: activates the version
    await PublicationLoader(db_session).publish(
        kb.id, verification=report, approved_documents=approved, total_documents=len(entries)
    )
    await db_session.flush()
    from app.knowledge.repositories import KnowledgeRepository

    active = await KnowledgeRepository(db_session).get_active()
    assert active is not None and active.id == kb.id
