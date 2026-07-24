"""Ingestion pipeline orchestrator (Phase 3.1).

Drives the fixed stage order for ANY connector — no connector may bypass it:

    discover → (crawl→download) → extract → clean → normalize → metadata → validate
             → deduplicate → store → manifests

Produces normalized documents + manifests. **No embedding generation, no indexing, no LLM.**
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timezone

from app.ingestion.config import IngestionConfig
from app.ingestion.connectors.base import Connector
from app.ingestion.deduplicator import Deduplicator
from app.ingestion.jobs import Job
from app.ingestion.logging import get_ingestion_logger
from app.ingestion.manifest import (
    crawl_manifest,
    document_manifest,
    errors_manifest,
    statistics,
    warnings_manifest,
)
from app.ingestion.models import CrawlState, IngestedDocument
from app.ingestion.storage import FileStorage

_log = get_ingestion_logger()


@dataclass
class PipelineReport:
    job: Job
    documents: list[IngestedDocument] = field(default_factory=list)
    errors: list[dict] = field(default_factory=list)
    warnings: list[dict] = field(default_factory=list)
    manifests_written: list[str] = field(default_factory=list)


class IngestionPipeline:
    def __init__(self, connector: Connector, config: IngestionConfig | None = None) -> None:
        self.connector = connector
        self.config = config or connector.config
        self.storage = FileStorage(
            self.config.storage.output_dir, keep_raw_html=self.config.storage.keep_raw_html
        )
        self.dedup = Deduplicator(near_threshold=self.config.validation.near_duplicate_threshold)

    def _now(self) -> str:
        return datetime.now(UTC).isoformat()

    def run(self, *, dry_run: bool = False, resume: bool = False) -> PipelineReport:
        job = Job.new(self.connector.connector_id, self._now(), dry_run=dry_run)
        report = PipelineReport(job=job)

        # discover / resume state
        state = self.storage.load_state(self.connector.connector_id) if resume else None
        if state is None:
            state = self.connector.discover()
        self.dedup.seed(state.seen_urls, state.seen_content_checksums)

        for raw in self.connector.crawl(state):
            job.metrics.bump("pages_fetched")
            job.metrics.count_type(raw.page_type.value)

            # dedup by URL first
            if self.dedup.is_duplicate_url(raw.canonical_url):
                job.metrics.bump("duplicates")
                continue

            try:
                extracted = self.connector.extract(raw)
                job.metrics.bump("extracted")
                markdown = self.connector.clean(self.connector.normalize(extracted))
                job.metrics.bump("normalized")
            except Exception as exc:
                job.metrics.bump("errors")
                report.errors.append(
                    {"url": raw.url, "stage": "extract/normalize", "error": str(exc)}
                )
                continue

            doc = self.connector.build_document(raw, extracted, markdown)
            job.metrics.count_category(doc.category.value)

            # content dedup (checksum + near-duplicate)
            is_dup, reason = self.dedup.is_duplicate_content(doc.markdown)
            if is_dup:
                job.metrics.bump("duplicates")
                report.warnings.append(
                    {"url": doc.canonical_url, "warning": f"duplicate ({reason})"}
                )
                continue

            # validate
            result = self.connector.validate(doc)
            for w in result.warnings:
                report.warnings.append({"url": doc.canonical_url, "warning": w})
                job.metrics.bump("warnings")
            if not result.valid:
                job.metrics.bump("invalid")
                report.errors.append(
                    {
                        "url": doc.canonical_url,
                        "stage": "validate",
                        "error": "; ".join(result.errors),
                    }
                )
                continue
            job.metrics.bump("validated")

            # store (skip writes on dry-run)
            self.dedup.register(doc.canonical_url, doc.markdown)
            state.seen_urls.add(doc.canonical_url)
            state.seen_content_checksums.add(doc.normalized_checksum)
            if not dry_run:
                self.storage.save_document(doc, raw_html=raw.html)
                job.metrics.bump("saved")
            report.documents.append(doc)

        job.metrics.pages_skipped = sum(
            1 for kind, _ in getattr(self.connector, "events", []) if kind.startswith("skip")
        )
        job.metrics.retries = 0
        job.finished_at = self._now()

        if not dry_run:
            self._write_manifests(job, state, report)
            self.storage.save_state(self.connector.connector_id, state)

        _log.info(
            "ingestion.complete",
            extra={
                "event": "ingestion.complete",
                "job_id": job.job_id,
                "documents": len(report.documents),
                "errors": len(report.errors),
                "dry_run": dry_run,
            },
        )
        return report

    def _write_manifests(self, job: Job, state: CrawlState, report: PipelineReport) -> None:
        cid = self.connector.connector_id
        for name, obj in [
            ("crawl_manifest.json", crawl_manifest(job, state)),
            ("document_manifest.json", document_manifest(job, report.documents)),
            ("statistics.json", statistics(job)),
            ("errors.json", errors_manifest(job, report.errors)),
            ("warnings.json", warnings_manifest(job, report.warnings)),
        ]:
            report.manifests_written.append(self.storage.save_manifest(cid, name, obj))


__all__ = ["IngestionPipeline", "PipelineReport"]
