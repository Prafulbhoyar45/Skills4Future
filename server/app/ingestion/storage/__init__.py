"""Filesystem storage (Phase 3.1).

Persists each ingested document as a re-indexable bundle so a later phase can register it with
the Knowledge Platform WITHOUT re-crawling:

    <output>/<connector>/<document_id>/
        raw.html          (optional; original bytes)
        content.md        (normalized Markdown)
        metadata.json     (full document model incl. checksums)
    <output>/<connector>/manifests/*.json
    <output>/<connector>/crawl_state.json

Also stores crawl state for incremental/resumable crawls. Stdlib only.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from app.ingestion.models import CrawlState, IngestedDocument


def _safe(name: str) -> str:
    # Replace path-illegal chars (incl. ':' and '/') so connector ids like
    # "website:skills4future.in" become valid directory names cross-platform (Windows-safe).
    return re.sub(r"[^a-zA-Z0-9._-]", "_", name)


class FileStorage:
    def __init__(self, output_dir: str, *, keep_raw_html: bool = True) -> None:
        self._root = Path(output_dir)
        self._keep_raw = keep_raw_html

    def _connector_dir(self, connector_id: str) -> Path:
        return self._root / _safe(connector_id)

    def save_document(self, doc: IngestedDocument, *, raw_html: str | None = None) -> str:
        base = self._connector_dir(doc.source) / doc.document_id
        base.mkdir(parents=True, exist_ok=True)
        (base / "content.md").write_text(doc.markdown, encoding="utf-8")
        (base / "metadata.json").write_text(
            json.dumps(doc.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8"
        )
        if self._keep_raw and raw_html is not None:
            (base / "raw.html").write_text(raw_html, encoding="utf-8")
        return str(base)

    def save_manifest(self, connector_id: str, name: str, obj: dict) -> str:
        d = self._connector_dir(connector_id) / "manifests"
        d.mkdir(parents=True, exist_ok=True)
        path = d / name
        path.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")
        return str(path)

    def save_state(self, connector_id: str, state: CrawlState) -> str:
        d = self._connector_dir(connector_id)
        d.mkdir(parents=True, exist_ok=True)
        path = d / "crawl_state.json"
        path.write_text(json.dumps(state.to_dict(), indent=2), encoding="utf-8")
        return str(path)

    def load_state(self, connector_id: str) -> CrawlState | None:
        path = self._connector_dir(connector_id) / "crawl_state.json"
        if not path.exists():
            return None
        return CrawlState.from_dict(json.loads(path.read_text(encoding="utf-8")))

    def load_manifest(self, connector_id: str, name: str) -> dict | None:
        path = self._connector_dir(connector_id) / "manifests" / name
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


__all__ = ["FileStorage"]
