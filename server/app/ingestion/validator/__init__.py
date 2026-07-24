"""Validation (Phase 3.1): UTF-8, min/max size, valid Markdown, required metadata, malformed.

Deterministic checks producing structured results the pipeline aggregates into warnings/errors.
No AI.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.ingestion.config import ValidationConfig
from app.ingestion.models import IngestedDocument


@dataclass
class ValidationResult:
    valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def validate(doc: IngestedDocument, config: ValidationConfig) -> ValidationResult:
    errors: list[str] = []
    warnings: list[str] = []

    # UTF-8 round-trip.
    try:
        doc.markdown.encode("utf-8").decode("utf-8")
    except UnicodeError:
        errors.append("content is not valid UTF-8")

    size = len(doc.markdown.encode("utf-8"))
    if len(doc.markdown.strip()) < config.min_content_chars:
        errors.append(f"content too short (<{config.min_content_chars} chars)")
    if size > config.max_content_bytes:
        errors.append(f"content too large (>{config.max_content_bytes} bytes)")

    if not doc.title.strip():
        errors.append("missing title")
    if not doc.canonical_url.strip():
        errors.append("missing canonical_url")
    if not doc.metadata.category:
        errors.append("missing category metadata")

    # Basic Markdown sanity: no unclosed code fences; headings present for long docs.
    if doc.markdown.count("```") % 2 != 0:
        errors.append("unbalanced code fences (malformed markdown)")
    if doc.metadata.word_count > 300 and not re.search(r"^#{1,6}\s", doc.markdown, re.M):
        warnings.append("long document has no headings")

    return ValidationResult(valid=not errors, errors=errors, warnings=warnings)


__all__ = ["ValidationResult", "validate"]
