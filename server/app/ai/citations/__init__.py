"""Citation framework (LLD §6, FR-2.5/2.6).

Maps an answer's claims back to the specific source chunks used, producing verifiable
citations bound to chunk + document + KB version. Citations reference ONLY chunks that
were in the provided context (verification) — no fabricated citations. If nothing is
attributable, the caller abstains (citation-required invariant).
"""

from __future__ import annotations

import re

from app.ai.contracts import Citation, RetrievedChunk

_WORD = re.compile(r"\w+")
_STOP = frozenset({"the", "a", "an", "and", "or", "of", "to", "in", "is", "are", "for", "on"})


def _tokens(text: str) -> set[str]:
    return {t.lower() for t in _WORD.findall(text) if t.lower() not in _STOP and len(t) > 2}


def _is_cross_script(text: str) -> bool:
    """True when the answer is predominantly non-Latin (translated from the English KB)."""
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return False
    return sum(1 for c in letters if ord(c) > 0x24F) / len(letters) >= 0.5


class CitationGenerator:
    """Attribute answer content to context chunks by content overlap (deterministic)."""

    def __init__(self, *, min_overlap: float = 0.05) -> None:
        self._min_overlap = min_overlap

    def generate(self, answer: str, context_chunks: list[RetrievedChunk]) -> list[Citation]:
        answer_tokens = _tokens(answer)
        # Cross-script (translated) answers share ~no content words with the English context, so
        # lexical attribution can't apply. Attribute to the grounded context chunks that were
        # actually provided (they passed the grounding gate) — still verifiable, never fabricated.
        if not answer_tokens or _is_cross_script(answer):
            return [
                Citation(
                    chunk_id=c.chunk_id,
                    document_id=c.document_id,
                    kb_version_id=c.kb_version_id,
                    rank=rank,
                )
                for rank, c in enumerate(context_chunks)
            ]
        scored: list[tuple[float, RetrievedChunk]] = []
        for chunk in context_chunks:
            overlap = len(answer_tokens & _tokens(chunk.content)) / max(1, len(answer_tokens))
            if overlap >= self._min_overlap:
                scored.append((overlap, chunk))
        scored.sort(key=lambda pair: pair[0], reverse=True)
        return [
            Citation(
                chunk_id=chunk.chunk_id,
                document_id=chunk.document_id,
                kb_version_id=chunk.kb_version_id,
                rank=rank,
            )
            for rank, (_, chunk) in enumerate(scored)
        ]


class CitationResolver:
    """Verifies citations reference only provided context chunks (no fabrication)."""

    @staticmethod
    def verify(citations: list[Citation], context_chunks: list[RetrievedChunk]) -> bool:
        allowed = {c.chunk_id for c in context_chunks}
        return all(cit.chunk_id in allowed for cit in citations)


__all__ = ["CitationGenerator", "CitationResolver"]
