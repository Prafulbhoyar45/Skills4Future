"""Manifest builders (Phase 3.1).

Produces the five manifests the success criteria require:
  crawl_manifest.json · document_manifest.json · statistics.json · errors.json · warnings.json

Manifests are the audit + hand-off surface: a later phase reads document_manifest.json to
register the normalized documents with the Knowledge Platform (no re-crawl).
"""

from __future__ import annotations

from app.ingestion.jobs import Job
from app.ingestion.models import CrawlState, IngestedDocument


def crawl_manifest(job: Job, state: CrawlState) -> dict:
    return {
        "job_id": job.job_id,
        "connector_id": job.connector_id,
        "root_url": state.root_url,
        "domain": state.domain,
        "started_at": job.started_at,
        "finished_at": job.finished_at,
        "urls_discovered": len(state.discovered),
        "urls_visited": len(state.visited),
        "pages_fetched": job.metrics.pages_fetched,
        "pages_skipped": job.metrics.pages_skipped,
    }


def document_manifest(job: Job, documents: list[IngestedDocument]) -> dict:
    return {
        "job_id": job.job_id,
        "connector_id": job.connector_id,
        "count": len(documents),
        "documents": [
            {
                "document_id": d.document_id,
                "canonical_url": d.canonical_url,
                "title": d.title,
                "page_type": d.page_type.value,
                "category": d.category.value,
                "language": d.language,
                "normalized_checksum": d.normalized_checksum,
                "word_count": d.metadata.word_count,
                "approval_state": d.approval_state.value,
                "path": f"{d.document_id}/",
            }
            for d in documents
        ],
    }


def statistics(job: Job) -> dict:
    m = job.metrics
    return {
        "job_id": job.job_id,
        "duration": {"started_at": job.started_at, "finished_at": job.finished_at},
        "metrics": m.to_dict(),
    }


def errors_manifest(job: Job, errors: list[dict]) -> dict:
    return {"job_id": job.job_id, "count": len(errors), "errors": errors}


def warnings_manifest(job: Job, warnings: list[dict]) -> dict:
    return {"job_id": job.job_id, "count": len(warnings), "warnings": warnings}


__all__ = [
    "crawl_manifest",
    "document_manifest",
    "errors_manifest",
    "statistics",
    "warnings_manifest",
]
