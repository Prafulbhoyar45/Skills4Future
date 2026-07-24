"""Ingestion jobs (Phase 3.1). Job identity + timing for observability/audit."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field

from app.ingestion.metrics import IngestionMetrics


@dataclass
class Job:
    job_id: str
    connector_id: str
    started_at: str
    finished_at: str | None = None
    dry_run: bool = False
    metrics: IngestionMetrics = field(default_factory=IngestionMetrics)

    @staticmethod
    def new(connector_id: str, started_at: str, *, dry_run: bool = False) -> Job:
        return Job(
            job_id=f"job-{uuid.uuid4().hex[:12]}",
            connector_id=connector_id,
            started_at=started_at,
            dry_run=dry_run,
        )

    def to_dict(self) -> dict:
        return {
            "job_id": self.job_id,
            "connector_id": self.connector_id,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "dry_run": self.dry_run,
            "metrics": self.metrics.to_dict(),
        }


__all__ = ["Job"]
