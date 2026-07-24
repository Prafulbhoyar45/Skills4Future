"""PDF knowledge connector (Phase 3.1 extension).

Implements the SAME :class:`~app.ingestion.connectors.base.Connector` contract as the
``WebsiteConnector``: only the source-specific stages (``discover``/``crawl``/``download``/
``extract``) live here. Every shared stage — ``normalize``, ``clean``, ``metadata``, ``checksum``,
``validate``, ``build_document``, ``save`` — is INHERITED, so registration, chunking, embedding and
publication remain the single existing implementation. No second pipeline, no duplicated logic.

Reads a document repository (default ``knowledge_sources/``) recursively, associating every PDF with
its sibling folder ``metadata.json`` and its per-file ``<stem>.manifest.json``.

Read-only and non-destructive: it NEVER OCRs, repairs, rewrites or edits a document. Unsupported or
defective files (encrypted / corrupted / empty / image-only / duplicate) are SKIPPED and REPORTED via
:attr:`PdfConnector.issues`.

``pypdf`` is an opt-in extra (``ingestion-pdf``); the import is guarded so the rest of the ingestion
framework works without it.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from app.ingestion.config import IngestionConfig
from app.ingestion.connectors.base import Connector, ExtractResult
from app.ingestion.models import BlockType, ContentBlock, CrawlState, PageType, RawPage

# Minimum average characters per page below which a PDF is treated as image-only/scanned.
_SCANNED_CHARS_PER_PAGE = 40
# Directory name marking quarantined source documents (RC1 remediation H-4). Anything beneath a
# folder with this name is EXCLUDED from discovery: the file stays in the repository for audit and
# provenance, but is never ingested until an owner re-files it.
QUARANTINE_DIR = "_quarantine"
# Domain (folder) -> PageType. Unknown domains fall back to PROGRAM (generic knowledge).
_PAGE_TYPES = {
    "home": PageType.HOMEPAGE,
    "about_program": PageType.ABOUT,
    "need_for_program": PageType.ABOUT,
    "learner_journey": PageType.ABOUT,
    "program_partners": PageType.ABOUT,
    "faqs": PageType.FAQ,
    "contact": PageType.CONTACT,
    "policies": PageType.POLICY,
}


@dataclass
class PdfIssue:
    """A skipped or flagged document (reported, never repaired)."""

    path: str
    kind: str            # encrypted | corrupted | empty | image_only | duplicate
    detail: str = ""

    def to_dict(self) -> dict:
        return {"path": self.path, "kind": self.kind, "detail": self.detail}


@dataclass
class PdfDocumentInfo:
    """Per-document validation facts (pages, text length, hash, sidecar consistency)."""

    path: str
    document_id: str = ""
    title: str = ""
    domain: str = ""
    pages: int = 0
    text_chars: int = 0
    file_sha256: str = ""
    manifest_ok: bool = False
    metadata_ok: bool = False
    inconsistencies: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return self.__dict__.copy()


class PdfConnector(Connector):
    """Source connector for a local PDF knowledge repository."""

    connector_version = "3.1.0"

    def __init__(
        self,
        config: IngestionConfig | None = None,
        *,
        root: str | Path = "knowledge_sources",
    ) -> None:
        super().__init__(config or IngestionConfig())
        self._root = Path(root)
        self.connector_id = f"pdf:{self._root.name}"
        self._issues: list[PdfIssue] = []
        self._docs: list[PdfDocumentInfo] = []
        self._seen_hashes: dict[str, str] = {}          # file sha256 -> first path seen
        self._ctx: dict[str, dict] = {}                 # canonical_url -> extraction context

    # ---- observability (consumed by reports; no pipeline coupling) ----
    @property
    def issues(self) -> list[PdfIssue]:
        return self._issues

    @property
    def documents(self) -> list[PdfDocumentInfo]:
        return self._docs

    @property
    def root(self) -> Path:
        return self._root

    # ---- source-specific stages ----
    def discover(self) -> CrawlState:
        """Recursively discover every PDF under the repository root. No hardcoded folders."""
        state = CrawlState(root_url=f"pdf://{self._root.name}", domain=self._root.name)
        for path in sorted(self._root.rglob("*")):
            if not path.is_file() or path.suffix.lower() != ".pdf":
                continue  # non-PDF files are not knowledge sources for this connector
            if QUARANTINE_DIR in path.parts:
                continue  # quarantined document — retained for audit, excluded from ingestion
            canonical = self._canonical(path)
            state.discovered.add(canonical)
            state.queued.append((canonical, 0))
        return state

    def crawl(self, state: CrawlState) -> Iterator[RawPage]:
        """Yield one RawPage per valid PDF; defective/duplicate files are skipped + reported."""
        for canonical, _depth in list(state.queued):
            if canonical in state.visited:
                continue
            state.visited.add(canonical)
            raw = self.download(canonical)
            if raw is not None:
                yield raw

    def download(self, url: str) -> RawPage | None:
        """Open + extract one PDF. Returns None (recording an issue) for defective documents."""
        path = self._path_of(url)
        rel = self._rel(path)
        try:
            reader = self._reader(path)
        except ImportError:
            raise
        except Exception as exc:  # noqa: BLE001 — any parse failure = corrupted; report + skip
            self._issues.append(PdfIssue(rel, "corrupted", f"{type(exc).__name__}: {exc}"))
            return None

        if reader is None:
            return None  # encrypted; issue already recorded

        pages = len(reader.pages)
        if pages == 0:
            self._issues.append(PdfIssue(rel, "empty", "0 pages"))
            return None

        try:
            text = "\n".join((page.extract_text() or "") for page in reader.pages).strip()
        except Exception as exc:  # noqa: BLE001
            self._issues.append(PdfIssue(rel, "corrupted", f"text extraction failed: {exc}"))
            return None

        if not text:
            self._issues.append(
                PdfIssue(rel, "image_only", f"{pages} pages, 0 extractable characters"))
            return None
        if len(text) / max(pages, 1) < _SCANNED_CHARS_PER_PAGE:
            self._issues.append(PdfIssue(
                rel, "image_only",
                f"{pages} pages, {len(text)} chars (<{_SCANNED_CHARS_PER_PAGE}/page) — likely scanned"))
            return None

        file_hash = hashlib.sha256(path.read_bytes()).hexdigest()
        if file_hash in self._seen_hashes:
            self._issues.append(PdfIssue(
                rel, "duplicate", f"identical sha256 to {self._seen_hashes[file_hash]}"))
            return None
        self._seen_hashes[file_hash] = rel

        manifest, meta = self._sidecars(path)
        info = PdfDocumentInfo(
            path=rel,
            title=manifest.get("title") or path.stem.replace("_", " "),
            domain=meta.get("domain") or self._rel(path.parent),
            pages=pages,
            text_chars=len(text),
            file_sha256=file_hash,
            manifest_ok=bool(manifest),
            metadata_ok=bool(meta),
            inconsistencies=self._consistency(path, manifest, meta),
        )
        self._docs.append(info)

        canonical = self._canonical(path)
        self._ctx[canonical] = {"text": text, "manifest": manifest, "meta": meta, "info": info}
        return RawPage(
            url=canonical,
            canonical_url=canonical,
            html=text,                                   # raw extract (drives raw_checksum)
            page_type=self._page_type(info.domain),
            depth=0,
            fetched_at=datetime.now(UTC).isoformat(),
            last_modified=datetime.fromtimestamp(path.stat().st_mtime, UTC).isoformat(),
            status=200,
        )

    def extract(self, raw: RawPage) -> ExtractResult:
        """Map extracted PDF text onto the SHARED ContentBlock model consumed by `normalize`."""
        ctx = self._ctx.get(raw.canonical_url, {})
        manifest: dict = ctx.get("manifest", {})
        info: PdfDocumentInfo | None = ctx.get("info")
        title = manifest.get("title") or (info.title if info else raw.canonical_url)
        if info is not None:
            info.document_id = self._document_id(raw.canonical_url)
        return ExtractResult(
            title=str(title).strip(),
            language=manifest.get("language") or "en",
            canonical_url=raw.canonical_url,
            last_modified=raw.last_modified,
            blocks=_blocks_from_text(ctx.get("text", raw.html)),
        )

    # ---- helpers ----
    def _reader(self, path: Path):  # type: ignore[no-untyped-def]
        try:
            from pypdf import PdfReader
        except ImportError as exc:  # pragma: no cover - environment guard
            raise ImportError(
                "PdfConnector requires the 'ingestion-pdf' extra (pypdf). "
                "Install with: pip install -e '.[ingestion-pdf]'"
            ) from exc
        reader = PdfReader(str(path))
        if reader.is_encrypted:
            self._issues.append(
                PdfIssue(self._rel(path), "encrypted", "password-protected — skipped"))
            return None
        return reader

    def _canonical(self, path: Path) -> str:
        return f"pdf://{self._root.name}/{self._rel(path)}"

    def _path_of(self, canonical: str) -> Path:
        return self._root / canonical.split(f"pdf://{self._root.name}/", 1)[-1]

    def _rel(self, path: Path) -> str:
        try:
            return path.relative_to(self._root).as_posix()
        except ValueError:
            return path.as_posix()

    @staticmethod
    def _page_type(domain: str) -> PageType:
        for key, value in _PAGE_TYPES.items():
            if domain.rstrip("/").endswith(key):
                return value
        return PageType.PROGRAM

    def _sidecars(self, path: Path) -> tuple[dict, dict]:
        """Associate the PDF with its per-file manifest.json and its folder metadata.json."""
        return (
            _read_json(path.parent / f"{path.stem}.manifest.json"),
            _read_json(path.parent / "metadata.json"),
        )

    def _consistency(self, path: Path, manifest: dict, meta: dict) -> list[str]:
        """Validate sidecar presence + agreement. Reported only — never auto-corrected."""
        problems: list[str] = []
        if not manifest:
            problems.append("missing or unreadable <stem>.manifest.json")
        if not meta:
            problems.append("missing or unreadable metadata.json")
        if manifest and meta:
            m_lang, d_lang = manifest.get("language"), meta.get("language")
            if m_lang and d_lang and m_lang != d_lang:
                problems.append(f"language mismatch: manifest={m_lang} metadata={d_lang}")
            m_pri, d_pri = manifest.get("priority"), meta.get("priority")
            if m_pri and d_pri and str(m_pri).lower() != str(d_pri).lower():
                problems.append(f"priority mismatch: manifest={m_pri} metadata={d_pri}")
            domain = str(meta.get("domain", ""))
            if domain and not self._rel(path.parent).endswith(domain.split("/")[-1]):
                problems.append(
                    f"metadata.domain '{domain}' does not match folder '{self._rel(path.parent)}'")
        return problems


def _read_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:  # noqa: BLE001 — an absent/invalid sidecar is surfaced by _consistency
        return {}


def _blocks_from_text(text: str) -> list[ContentBlock]:
    """Map extracted PDF text onto the shared ContentBlock model (paragraph / list / table).

    Deliberately conservative: structure is only claimed when clearly present, so no content is
    invented and nothing is rewritten.
    """
    blocks: list[ContentBlock] = []
    for raw_para in text.replace("\r\n", "\n").split("\n\n"):
        lines = [ln.rstrip() for ln in raw_para.splitlines() if ln.strip()]
        if not lines:
            continue
        rows = [_columns(ln) for ln in lines]
        widths = {len(r) for r in rows}
        # table: >= 2 consecutive lines splitting into the same number (>= 2) of columns
        if len(lines) >= 2 and len(widths) == 1 and next(iter(widths)) >= 2:
            blocks.append(ContentBlock(type=BlockType.TABLE, rows=rows))
            continue
        if all(_is_item(ln) for ln in lines):
            blocks.append(ContentBlock(
                type=BlockType.LIST, items=[_strip_bullet(ln) for ln in lines]))
            continue
        blocks.append(ContentBlock(type=BlockType.PARAGRAPH, text=" ".join(lines).strip()))
    return blocks


def _columns(line: str) -> list[str]:
    return [c.strip() for c in re.split(r"\s{2,}|\t|\s*\|\s*", line) if c.strip()]


def _is_item(line: str) -> bool:
    return bool(re.match(r"^\s*([-*•●▪]|\d{1,2}[.)])\s+\S", line))


def _strip_bullet(line: str) -> str:
    return re.sub(r"^\s*([-*•●▪]|\d{1,2}[.)])\s+", "", line).strip()


__all__ = ["PdfConnector", "PdfIssue", "PdfDocumentInfo"]
