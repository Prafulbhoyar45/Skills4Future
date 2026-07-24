"""Metadata inference (Phase 3.1): category/language/keywords/reading time/word count.

Deterministic heuristics over URL + title + content. No AI. Language defaults to the page's
declared ``lang`` or ``en``.
"""

from __future__ import annotations

import re
from collections import Counter

from app.ingestion.models import Category, DocumentMetadata, PageType

_WORDS_PER_MINUTE = 200
_STOPWORDS = {
    "the",
    "and",
    "for",
    "with",
    "you",
    "your",
    "our",
    "are",
    "this",
    "that",
    "from",
    "will",
    "can",
    "all",
    "not",
    "have",
    "has",
    "was",
    "who",
    "what",
    "how",
    "why",
    "a",
    "an",
    "of",
    "to",
    "in",
    "on",
    "is",
    "it",
    "as",
    "at",
    "by",
    "or",
    "be",
}

_CATEGORY_BY_PAGE = {
    PageType.FOUNDATION_COURSE: Category.FOUNDATION,
    PageType.ADVANCED_COURSE: Category.ADVANCED,
    PageType.COURSE: Category.COURSE,
    PageType.FAQ: Category.FAQ,
    PageType.POLICY: Category.POLICY,
    PageType.ABOUT: Category.ABOUT,
    PageType.CONTACT: Category.CONTACT,
    PageType.PROGRAM: Category.PROGRAM,
    PageType.ELIGIBILITY: Category.PROGRAM,
    PageType.HOMEPAGE: Category.PROGRAM,
}


def _keywords(text: str, k: int = 12) -> list[str]:
    tokens = re.findall(r"[a-zA-Z][a-zA-Z\-]{2,}", text.lower())
    freq = Counter(t for t in tokens if t not in _STOPWORDS)
    return [w for w, _ in freq.most_common(k)]


def infer(
    *, markdown: str, title: str, page_type: PageType, language: str | None
) -> DocumentMetadata:
    words = len(re.findall(r"\S+", markdown))
    category = _CATEGORY_BY_PAGE.get(page_type, Category.GENERAL)
    program = (
        "Skills4Future"
        if category in (Category.PROGRAM, Category.FOUNDATION, Category.ADVANCED, Category.COURSE)
        else None
    )
    course = (
        title
        if page_type in (PageType.FOUNDATION_COURSE, PageType.ADVANCED_COURSE, PageType.COURSE)
        else None
    )
    return DocumentMetadata(
        category=category,
        language=(language or "en"),
        keywords=_keywords(f"{title} {markdown}"),
        reading_time_minutes=max(1, round(words / _WORDS_PER_MINUTE)),
        word_count=words,
        program=program,
        course=course,
    )


__all__ = ["infer"]
