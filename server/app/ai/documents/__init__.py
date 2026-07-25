"""Document Intelligence — a second, session-isolated retrieval source (Source B) that reuses the
existing embedding + generation stack without modifying the Knowledge Base pipeline."""

from app.ai.documents.contracts import (
    DocumentAnswer,
    DocumentCitation,
    DocumentError,
    DocumentFormat,
    DocumentTooLargeError,
    ParsedDocument,
    UnsupportedDocumentError,
)
from app.ai.documents.parser import detect_format, parse
from app.ai.documents.qa import DocumentIntelligence
from app.ai.documents.workspace import DocumentWorkspace

__all__ = [
    "DocumentAnswer",
    "DocumentCitation",
    "DocumentError",
    "DocumentFormat",
    "DocumentIntelligence",
    "DocumentTooLargeError",
    "DocumentWorkspace",
    "ParsedDocument",
    "UnsupportedDocumentError",
    "detect_format",
    "parse",
]
