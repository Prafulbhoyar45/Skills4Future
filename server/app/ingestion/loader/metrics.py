"""Loader metrics (Phase 3.2 §12). Throughput + counts for observability."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class LoaderMetrics:
    documents_registered: int = 0
    documents_duplicate: int = 0
    documents_rejected: int = 0
    documents_approved: int = 0
    chunks_created: int = 0
    embeddings_created: int = 0
    vectors_stored: int = 0
    skipped: int = 0
    failures: int = 0
    retries: int = 0
    duration_seconds: float = 0.0

    @property
    def chunks_per_sec(self) -> float:
        return self.chunks_created / self.duration_seconds if self.duration_seconds else 0.0

    @property
    def vectors_per_sec(self) -> float:
        return self.vectors_stored / self.duration_seconds if self.duration_seconds else 0.0

    def to_dict(self) -> dict:
        d = self.__dict__.copy()
        d["chunks_per_sec"] = round(self.chunks_per_sec, 2)
        d["vectors_per_sec"] = round(self.vectors_per_sec, 2)
        return d


__all__ = ["LoaderMetrics"]
