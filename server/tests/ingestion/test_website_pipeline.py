"""Website ingestion pipeline tests (Phase 3.1). Offline via the fixture fetch — NO network, NO AI.

Covers: connector stages, extraction (boilerplate stripped), normalization (Markdown), metadata,
deduplication (URL + content), validation, page-type classification, ignored-page filtering,
dry-run (no writes), full run (docs + manifests), incremental resume.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from app.ingestion.config import DEFAULT_CONFIG, IngestionConfig
from app.ingestion.connectors.website import WebsiteConnector, discovery
from app.ingestion.models import PageType
from app.ingestion.pipeline import IngestionPipeline


def _config(tmp_path) -> IngestionConfig:  # type: ignore[no-untyped-def]
    storage = replace(DEFAULT_CONFIG.storage, output_dir=str(tmp_path / "store"))
    crawl = replace(DEFAULT_CONFIG.crawl, max_pages=50, max_depth=3)
    return IngestionConfig(crawl=crawl, validation=DEFAULT_CONFIG.validation, storage=storage)


# ---- discovery unit tests (no fetch) ----
@pytest.mark.unit
def test_canonicalize_strips_fragment_and_tracking() -> None:
    assert (
        discovery.canonicalize("https://skills4future.in/foundation/#x?utm_source=g")
        == "https://skills4future.in/foundation"
    )
    assert discovery.canonicalize("https://Skills4Future.in/") == "https://skills4future.in/"


@pytest.mark.unit
def test_domain_scope_and_ignore() -> None:
    c = DEFAULT_CONFIG.crawl
    assert discovery.same_domain("https://skills4future.in/x", c.allowed_domains)
    assert not discovery.same_domain("https://twitter.com/x", c.allowed_domains)
    assert discovery.is_ignored("https://skills4future.in/login", c)
    assert discovery.is_ignored("https://skills4future.in/file.pdf", c)


@pytest.mark.unit
def test_page_type_classification() -> None:
    c = DEFAULT_CONFIG.crawl
    assert discovery.classify("https://skills4future.in/", None, c) is PageType.HOMEPAGE
    assert discovery.classify("https://skills4future.in/faq", None, c) is PageType.FAQ
    assert (
        discovery.classify("https://skills4future.in/foundation", None, c)
        is PageType.FOUNDATION_COURSE
    )
    assert discovery.classify("https://skills4future.in/login", None, c) is PageType.IGNORED


# ---- full pipeline (fixture fetch) ----
@pytest.mark.unit
def test_pipeline_produces_documents_and_manifests(tmp_path, fake_fetch) -> None:  # type: ignore[no-untyped-def]
    config = _config(tmp_path)
    connector = WebsiteConnector(config, fetch=fake_fetch)
    report = IngestionPipeline(connector, config).run()

    assert len(report.documents) >= 4  # home, foundation, advanced, faq, policy (faqs deduped)
    titles = {d.title for d in report.documents}
    assert "Foundation Course" in titles

    # Boilerplate stripped; meaningful content kept.
    home = next(d for d in report.documents if d.page_type is PageType.HOMEPAGE)
    assert "# Skills4Future" in home.markdown
    assert "- Industry-aligned training" in home.markdown
    assert "cookies" not in home.markdown.lower()
    assert "all rights reserved" not in home.markdown.lower()

    # Table normalized to Markdown.
    foundation = next(d for d in report.documents if d.title == "Foundation Course")
    assert "| Module | Duration |" in foundation.markdown
    assert foundation.category.value == "foundation"
    assert foundation.metadata.word_count > 0

    # Manifests written.
    names = {Path(p).name for p in report.manifests_written}
    assert names == {
        "crawl_manifest.json",
        "document_manifest.json",
        "statistics.json",
        "errors.json",
        "warnings.json",
    }

    # Stored bundle is re-indexable.
    doc_dir = Path(config.storage.output_dir)
    md_files = list(doc_dir.rglob("content.md"))
    meta_files = list(doc_dir.rglob("metadata.json"))
    assert len(md_files) == len(report.documents) == len(meta_files)


@pytest.mark.unit
def test_content_deduplication(tmp_path, fake_fetch) -> None:  # type: ignore[no-untyped-def]
    config = _config(tmp_path)
    report = IngestionPipeline(WebsiteConnector(config, fetch=fake_fetch), config).run()
    # /faq and /faqs have identical content → only one survives.
    faqs = [d for d in report.documents if d.category.value == "faq"]
    assert len(faqs) == 1
    assert report.job.metrics.duplicates >= 1


@pytest.mark.unit
def test_login_and_external_never_ingested(tmp_path, fake_fetch) -> None:  # type: ignore[no-untyped-def]
    config = _config(tmp_path)
    report = IngestionPipeline(WebsiteConnector(config, fetch=fake_fetch), config).run()
    urls = {d.canonical_url for d in report.documents}
    assert not any("/login" in u or "/dashboard" in u for u in urls)
    assert not any("twitter.com" in u for u in urls)


@pytest.mark.unit
def test_dry_run_writes_nothing(tmp_path, fake_fetch) -> None:  # type: ignore[no-untyped-def]
    config = _config(tmp_path)
    report = IngestionPipeline(WebsiteConnector(config, fetch=fake_fetch), config).run(dry_run=True)
    assert len(report.documents) >= 4
    assert not Path(config.storage.output_dir).exists() or not list(
        Path(config.storage.output_dir).rglob("content.md")
    )
    assert report.job.metrics.saved == 0


@pytest.mark.unit
def test_incremental_resume_skips_seen(tmp_path, fake_fetch) -> None:  # type: ignore[no-untyped-def]
    config = _config(tmp_path)
    IngestionPipeline(WebsiteConnector(config, fetch=fake_fetch), config).run()
    # Second run resumes from saved state → all URLs already seen → 0 new documents.
    second = IngestionPipeline(WebsiteConnector(config, fetch=fake_fetch), config).run(resume=True)
    assert len(second.documents) == 0
