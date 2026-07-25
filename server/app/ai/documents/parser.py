"""Document parsing → normalized (page, section, text) structure.

Text-extraction only. No lib is imported at module load; each format imports its parser lazily so
a missing optional dependency degrades to a clear :class:`UnsupportedDocumentError` (the honest
activation boundary) rather than crashing the process. Scanned/image-only PDFs are detected and
reported as needing OCR (which requires a system tesseract binary — not bundled).
"""

from __future__ import annotations

import io
import re
import uuid

from app.ai.documents.contracts import (
    DocPage,
    DocumentFormat,
    ParsedDocument,
    UnsupportedDocumentError,
)

_EXT_FORMAT = {
    "pdf": DocumentFormat.PDF,
    "docx": DocumentFormat.DOCX,
    "txt": DocumentFormat.TXT,
    "md": DocumentFormat.MARKDOWN,
    "markdown": DocumentFormat.MARKDOWN,
    "pptx": DocumentFormat.PPTX,
}


def detect_format(filename: str) -> DocumentFormat:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    fmt = _EXT_FORMAT.get(ext)
    if fmt is None:
        raise UnsupportedDocumentError(
            f"unsupported file type '.{ext}' — supported: pdf, docx, txt, md, pptx"
        )
    return fmt


def parse(filename: str, data: bytes) -> ParsedDocument:
    fmt = detect_format(filename)
    doc_id = uuid.uuid4()
    if fmt is DocumentFormat.TXT:
        pages, scanned = _parse_text(data), False
    elif fmt is DocumentFormat.MARKDOWN:
        pages, scanned = _parse_markdown(data), False
    elif fmt is DocumentFormat.PDF:
        pages, scanned = _parse_pdf(data)
    elif fmt is DocumentFormat.DOCX:
        pages, scanned = _parse_docx(data), False
    elif fmt is DocumentFormat.PPTX:
        pages, scanned = _parse_pptx(data), False
    else:  # pragma: no cover - exhaustive
        raise UnsupportedDocumentError(f"no parser for {fmt}")
    char_count = sum(len(p.text) for p in pages)
    return ParsedDocument(
        doc_id=doc_id, name=filename, fmt=fmt, pages=pages,
        char_count=char_count, scanned_image_only=scanned,
    )


def _decode(data: bytes) -> str:
    for enc in ("utf-8", "utf-16", "latin-1"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def _parse_text(data: bytes) -> list[DocPage]:
    return [DocPage(page_no=None, section=None, text=_decode(data).strip())]


def _parse_markdown(data: bytes) -> list[DocPage]:
    text = _decode(data)
    pages: list[DocPage] = []
    current_section: str | None = None
    buf: list[str] = []

    def flush() -> None:
        body = "\n".join(buf).strip()
        if body:
            pages.append(DocPage(page_no=None, section=current_section, text=body))

    for line in text.splitlines():
        m = re.match(r"^#{1,6}\s+(.*)", line)
        if m:
            flush()
            buf = []
            current_section = m.group(1).strip()
        else:
            buf.append(line)
    flush()
    return pages or [DocPage(page_no=None, section=None, text=text.strip())]


def _parse_pdf(data: bytes) -> tuple[list[DocPage], bool]:
    try:
        from pypdf import PdfReader
    except Exception as exc:  # pragma: no cover
        raise UnsupportedDocumentError("PDF parsing requires 'pypdf'") from exc
    reader = PdfReader(io.BytesIO(data))
    pages: list[DocPage] = []
    any_text = False
    for i, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            any_text = True
        pages.append(DocPage(page_no=i, section=None, text=text))
    # A PDF whose pages yield no extractable text is (almost certainly) scanned/image-only → OCR.
    scanned = bool(pages) and not any_text
    return pages, scanned


def _parse_docx(data: bytes) -> list[DocPage]:
    try:
        import docx  # python-docx
    except Exception as exc:
        raise UnsupportedDocumentError(
            "DOCX parsing requires 'python-docx' (not installed in this deployment)"
        ) from exc
    document = docx.Document(io.BytesIO(data))
    pages: list[DocPage] = []
    section: str | None = None
    buf: list[str] = []

    def flush() -> None:
        body = "\n".join(buf).strip()
        if body:
            pages.append(DocPage(page_no=None, section=section, text=body))

    for para in document.paragraphs:
        style = (para.style.name or "") if para.style else ""
        if style.lower().startswith("heading") and para.text.strip():
            flush()
            buf = []
            section = para.text.strip()
        elif para.text.strip():
            buf.append(para.text)
    flush()
    return pages or [DocPage(page_no=None, section=None, text="")]


def _parse_pptx(data: bytes) -> list[DocPage]:
    try:
        from pptx import Presentation  # python-pptx
    except Exception as exc:
        raise UnsupportedDocumentError(
            "PPTX parsing requires 'python-pptx' (not installed in this deployment)"
        ) from exc
    prs = Presentation(io.BytesIO(data))
    pages: list[DocPage] = []
    for i, slide in enumerate(prs.slides, start=1):
        title = None
        texts: list[str] = []
        for shape in slide.shapes:
            if not getattr(shape, "has_text_frame", False):
                continue
            frame_text = "\n".join(p.text for p in shape.text_frame.paragraphs).strip()
            if not frame_text:
                continue
            if title is None and shape == getattr(slide.shapes, "title", None):
                title = frame_text.splitlines()[0]
            texts.append(frame_text)
        pages.append(DocPage(page_no=i, section=title, text="\n".join(texts).strip()))
    return pages
