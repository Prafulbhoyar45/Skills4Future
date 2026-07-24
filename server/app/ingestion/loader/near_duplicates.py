"""Knowledge-base-wide near-duplicate detection (RC1 remediation H-3).

The crawl-time :class:`~app.ingestion.deduplicator.Deduplicator` only compares documents *within a
single connector run*, and the registration service deduplicates on an exact **content hash**.
Neither can detect the case that caused the RC1 retrieval regression: the same subject ingested
from two different sources (a website page and a PDF re-capture of that page). Byte-different, so
the hash matches nothing — yet semantically duplicated, producing competing vectors.

This module closes that gap by comparing an incoming document against the text **already present in
the knowledge base**, before chunking and embedding. It reuses the existing ``jaccard`` shingle
similarity — no second similarity implementation is introduced.
"""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.persistence.models import Chunk, Document
from app.ingestion.deduplicator import jaccard

# Default similarity at/above which two documents are considered the same knowledge.
# Mirrors ValidationConfig.near_duplicate_threshold so crawl-time and KB-wide behaviour agree.
DEFAULT_NEAR_DUPLICATE_THRESHOLD = 0.90


@dataclass(frozen=True)
class NearDuplicateMatch:
    """An incoming document matched an existing knowledge-base document."""

    document_id: str
    title: str
    similarity: float


class KnowledgeBaseDeduplicator:
    """Compares candidate documents against text already indexed in the knowledge base.

    Usage is explicit and opt-in: build with :meth:`load`, then call :meth:`find_duplicate` per
    candidate. Nothing runs implicitly, so existing pipelines are unaffected unless they call it.
    """

    def __init__(
        self,
        existing: list[tuple[str, str, str]] | None = None,
        *,
        threshold: float = DEFAULT_NEAR_DUPLICATE_THRESHOLD,
    ) -> None:
        # (document_id, title, text)
        self._existing: list[tuple[str, str, str]] = list(existing or [])
        self._threshold = threshold

    @classmethod
    async def load(
        cls,
        session: AsyncSession,
        *,
        threshold: float = DEFAULT_NEAR_DUPLICATE_THRESHOLD,
    ) -> KnowledgeBaseDeduplicator:
        """Materialise the comparison corpus from indexed chunk text (one entry per document)."""
        rows = (
            await session.execute(
                select(Chunk.document_id, Chunk.content, Document.title).join(
                    Document, Document.id == Chunk.document_id
                )
            )
        ).all()
        grouped: dict[str, list[str]] = {}
        titles: dict[str, str] = {}
        for document_id, content, title in rows:
            key = str(document_id)
            grouped.setdefault(key, []).append(content or "")
            titles[key] = title or ""
        existing = [(key, titles.get(key, ""), "\n".join(parts)) for key, parts in grouped.items()]
        return cls(existing, threshold=threshold)

    def find_duplicate(self, text: str) -> NearDuplicateMatch | None:
        """Return the best near-duplicate match at/above the threshold, or ``None``."""
        if not text or not text.strip():
            return None
        best: NearDuplicateMatch | None = None
        for document_id, title, existing_text in self._existing:
            score = jaccard(text, existing_text)
            if score >= self._threshold and (best is None or score > best.similarity):
                best = NearDuplicateMatch(document_id=document_id, title=title, similarity=score)
        return best

    def add(self, document_id: str, title: str, text: str) -> None:
        """Register a newly accepted document so later candidates in the same batch are compared."""
        self._existing.append((document_id, title, text))

    @property
    def corpus_size(self) -> int:
        return len(self._existing)


__all__ = [
    "DEFAULT_NEAR_DUPLICATE_THRESHOLD",
    "KnowledgeBaseDeduplicator",
    "NearDuplicateMatch",
]
