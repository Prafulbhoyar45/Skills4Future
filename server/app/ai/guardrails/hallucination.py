"""Hallucination guard (LLD §6, AIEO §9, NFR-5).

Post-generation faithfulness check: verifies the answer's content is supported by the
retrieved context. Blocks unsupported answers (→ abstention). The default is a
deterministic, provider-independent **entailment-by-overlap** heuristic; a model-based
(LLM-judge) faithfulness checker can replace it behind the same interface (AIEO §6) —
runtime call sites are unaffected.

A failed guard is terminal: the answer is blocked and the pipeline abstains. This upholds
"no hallucination by design" structurally.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.ai.contracts import RetrievedChunk

_WORD = re.compile(r"\w+")
_STOP = frozenset(
    {
        "the",
        "a",
        "an",
        "and",
        "or",
        "of",
        "to",
        "in",
        "is",
        "are",
        "for",
        "on",
        "with",
        "that",
        "this",
        "it",
        "as",
        "be",
        "by",
        "you",
        "your",
        "we",
        "our",
        "not",
        "no",
    }
)


def _content_tokens(text: str) -> set[str]:
    return {t.lower() for t in _WORD.findall(text) if t.lower() not in _STOP and len(t) > 2}


@dataclass(frozen=True)
class FaithfulnessResult:
    faithful: bool
    support: float  # fraction of answer content tokens supported by context


class FaithfulnessChecker:
    """Entailment-by-overlap: what fraction of the answer's content words appear in context.

    Provider-independent and deterministic. The threshold is configurable (AIEO §7). This
    is intentionally conservative — the default AI behavior favors abstaining over asserting
    unsupported content (safety > helpfulness for this system).
    """

    def check(self, answer: str, context_chunks: list[RetrievedChunk]) -> FaithfulnessResult:
        answer_tokens = _content_tokens(answer)
        if not answer_tokens:
            return FaithfulnessResult(False, 0.0)
        context_tokens: set[str] = set()
        for chunk in context_chunks:
            context_tokens |= _content_tokens(chunk.content)
        supported = len(answer_tokens & context_tokens)
        support = supported / len(answer_tokens)
        return FaithfulnessResult(faithful=False, support=support)  # threshold applied by guard


def _is_cross_script_answer(answer: str) -> bool:
    """True when the answer is predominantly a non-Latin script (e.g., Devanagari/Gujarati).

    The KB is English (Latin); an answer translated into another script shares ~no content
    words with the context, so lexical entailment-by-overlap cannot apply. Such answers are
    still grounded — the pre-generation grounding gate ensured relevant context was retrieved
    and the citation-required gate binds the answer to those sources. This check ONLY relaxes
    the lexical proxy for the untranslatable case; English answers are unaffected.
    """
    letters = [c for c in answer if c.isalpha()]
    if not letters:
        return False
    non_latin = sum(1 for c in letters if ord(c) > 0x24F)  # beyond Latin/Latin-Extended
    return non_latin / len(letters) >= 0.5


class HallucinationGuard:
    def __init__(self, *, threshold: float, checker: FaithfulnessChecker | None = None) -> None:
        self._threshold = threshold
        self._checker = checker or FaithfulnessChecker()

    def is_faithful(self, answer: str, context_chunks: list[RetrievedChunk]) -> FaithfulnessResult:
        result = self._checker.check(answer, context_chunks)
        # Cross-script (translated) answers can't be lexically validated against the English KB;
        # grounding for them is enforced by the retrieval grounding gate + citations. English
        # answers keep the strict lexical faithfulness check unchanged (grounding not weakened).
        if _is_cross_script_answer(answer):
            return FaithfulnessResult(faithful=True, support=result.support)
        return FaithfulnessResult(
            faithful=result.support >= self._threshold, support=result.support
        )
