"""Knowledge governance policies (EDD §6, SRS FR-5).

Centralizes governance rules so validation and workflow reference a single source:
supported formats, size limits, MIME↔format mapping, and the (TBC) source-precedence
policy for conflict resolution. Values come from settings where configurable.
"""

from __future__ import annotations

from app.infrastructure.persistence.enums import DocumentSourceFormat

# MIME → source format mapping (EDD §6 / FR-5.1). Extend as formats are added.
MIME_TO_FORMAT: dict[str, DocumentSourceFormat] = {
    "application/pdf": DocumentSourceFormat.PDF,
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": (
        DocumentSourceFormat.DOCX
    ),
    "text/html": DocumentSourceFormat.HTML,
    "text/markdown": DocumentSourceFormat.TEXT,
    "text/plain": DocumentSourceFormat.TEXT,
}


def format_for_mime(content_type: str) -> DocumentSourceFormat | None:
    """Resolve a MIME type to a supported source format, or None if unsupported."""
    return MIME_TO_FORMAT.get(content_type.split(";")[0].strip().lower())


def is_supported_format(fmt: DocumentSourceFormat) -> bool:
    from app.config import get_settings

    return fmt.value in set(get_settings().knowledge.supported_formats)


def max_file_size_bytes() -> int:
    from app.config import get_settings

    return get_settings().knowledge.max_file_size_bytes


class SourcePrecedencePolicy:
    """Conflict/precedence resolution policy (EDD §6 / FR-2.8).

    PLACEHOLDER: the concrete precedence rule (recency + source authority) is TBC
    (ARB OI-5) and is applied at retrieval time in the AI phase. Defined here as the
    seam so governance owns the rule, not ad-hoc code.
    """

    @staticmethod
    def is_ratified() -> bool:
        return False  # [TBC — ARB OI-5]
