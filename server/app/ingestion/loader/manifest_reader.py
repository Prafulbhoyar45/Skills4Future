"""Manifest reader + validator (Phase 3.2 §1). Pure I/O + hashing — no DB, offline-runnable.

Reads a Phase 3.1 connector store: ``<store>/<connector>/manifests/document_manifest.json`` plus
each bundle's ``content.md`` and ``metadata.json``. Validates checksums, metadata, paths, and
connector versions. Rejects invalid bundles (does not silently proceed).
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class ManifestEntry:
    document_id: str
    canonical_url: str
    title: str
    page_type: str
    category: str
    language: str
    normalized_checksum: str
    connector_version: str
    bundle_dir: Path
    markdown: str
    metadata: dict


@dataclass
class ManifestReadResult:
    connector_id: str
    entries: list[ManifestEntry] = field(default_factory=list)
    rejected: list[dict] = field(default_factory=list)

    @property
    def valid(self) -> bool:
        return not self.rejected


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()


def _connector_dir(store: Path, connector_id: str) -> Path:
    import re

    return store / re.sub(r"[^a-zA-Z0-9._-]", "_", connector_id)


def read_manifest(store_dir: str | Path, connector_id: str) -> ManifestReadResult:
    """Read + validate the document manifest for a connector. Rejects invalid bundles."""
    store = Path(store_dir)
    base = _connector_dir(store, connector_id)
    manifest_path = base / "manifests" / "document_manifest.json"
    result = ManifestReadResult(connector_id=connector_id)

    if not manifest_path.exists():
        result.rejected.append({"error": f"missing document_manifest.json at {manifest_path}"})
        return result

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for doc in manifest.get("documents", []):
        did = doc.get("document_id", "?")
        bundle = base / doc.get("path", did)
        content_path = bundle / "content.md"
        metadata_path = bundle / "metadata.json"

        # path checks
        if not content_path.exists() or not metadata_path.exists():
            result.rejected.append(
                {"document_id": did, "error": "missing content.md or metadata.json"}
            )
            continue

        markdown = content_path.read_text(encoding="utf-8")
        meta = json.loads(metadata_path.read_text(encoding="utf-8"))

        # checksum integrity (normalized_checksum == sha256(content.md))
        expected = doc.get("normalized_checksum")
        actual = _sha256_text(markdown)
        if expected != actual:
            result.rejected.append({"document_id": did, "error": "checksum mismatch"})
            continue

        # required metadata
        missing = [
            k for k in ("title", "language", "category", "connector_version") if not meta.get(k)
        ]
        if missing:
            result.rejected.append({"document_id": did, "error": f"missing metadata: {missing}"})
            continue

        result.entries.append(
            ManifestEntry(
                document_id=did,
                canonical_url=doc.get("canonical_url", ""),
                title=meta["title"],
                page_type=meta.get("page_type", doc.get("page_type", "static")),
                category=meta.get("category", "general"),
                language=meta.get("language", "en"),
                normalized_checksum=actual,
                connector_version=meta["connector_version"],
                bundle_dir=bundle,
                markdown=markdown,
                metadata=meta,
            )
        )
    return result


__all__ = ["ManifestEntry", "ManifestReadResult", "read_manifest"]
