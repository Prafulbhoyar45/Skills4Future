"""Resumable checkpoint (Phase 3.2). JSON state so any stage can resume idempotently."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Checkpoint:
    job_id: str
    connector_id: str
    kb_version_id: str | None = None
    stage: str = "manifest"
    processed_document_ids: set[str] = field(default_factory=set)
    embedded_chunk_ids: set[str] = field(default_factory=set)

    def to_dict(self) -> dict:
        return {
            "job_id": self.job_id,
            "connector_id": self.connector_id,
            "kb_version_id": self.kb_version_id,
            "stage": self.stage,
            "processed_document_ids": sorted(self.processed_document_ids),
            "embedded_chunk_ids": sorted(self.embedded_chunk_ids),
        }

    @classmethod
    def from_dict(cls, d: dict) -> Checkpoint:
        return cls(
            job_id=d["job_id"],
            connector_id=d["connector_id"],
            kb_version_id=d.get("kb_version_id"),
            stage=d.get("stage", "manifest"),
            processed_document_ids=set(d.get("processed_document_ids", [])),
            embedded_chunk_ids=set(d.get("embedded_chunk_ids", [])),
        )


class CheckpointStore:
    def __init__(self, path: str | Path) -> None:
        self._path = Path(path)

    def load(self) -> Checkpoint | None:
        if not self._path.exists():
            return None
        return Checkpoint.from_dict(json.loads(self._path.read_text(encoding="utf-8")))

    def save(self, cp: Checkpoint) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(json.dumps(cp.to_dict(), indent=2), encoding="utf-8")


__all__ = ["Checkpoint", "CheckpointStore"]
