"""Incremental change detection (Phase 3.2 §10). Pure — no DB, offline-runnable.

Compares the manifest to previously-registered content (by canonical_url + normalized checksum)
to classify NEW / CHANGED / UNCHANGED / DELETED. Only changed content is re-indexed; unchanged
vectors are never regenerated.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from app.ingestion.loader.manifest_reader import ManifestEntry


@dataclass
class ChangeSet:
    new: list[ManifestEntry] = field(default_factory=list)
    changed: list[ManifestEntry] = field(default_factory=list)
    unchanged: list[ManifestEntry] = field(default_factory=list)
    deleted_urls: list[str] = field(default_factory=list)

    @property
    def to_process(self) -> list[ManifestEntry]:
        return self.new + self.changed


def detect_changes(entries: list[ManifestEntry], prior: dict[str, str]) -> ChangeSet:
    """``prior`` maps canonical_url -> normalized_checksum from the last successful load."""
    cs = ChangeSet()
    seen = set()
    for e in entries:
        seen.add(e.canonical_url)
        old = prior.get(e.canonical_url)
        if old is None:
            cs.new.append(e)
        elif old != e.normalized_checksum:
            cs.changed.append(e)
        else:
            cs.unchanged.append(e)
    cs.deleted_urls = [url for url in prior if url not in seen]
    return cs


__all__ = ["ChangeSet", "detect_changes"]
