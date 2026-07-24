"""Deduplication (Phase 3.1): URL, checksum, content, and near-duplicate detection.

Deterministic, stdlib-only. Near-duplicate uses Jaccard similarity over word shingles.
State is provided by the caller (crawl state) so dedup works across incremental runs.
"""

from __future__ import annotations

import re


def normalized_content_checksum(markdown: str) -> str:
    import hashlib

    collapsed = re.sub(r"\s+", " ", markdown).strip().lower()
    return hashlib.sha256(collapsed.encode("utf-8", "replace")).hexdigest()


def _shingles(text: str, n: int = 5) -> set[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {" ".join(words[i : i + n]) for i in range(max(0, len(words) - n + 1))}


def jaccard(a: str, b: str) -> float:
    sa, sb = _shingles(a), _shingles(b)
    if not sa or not sb:
        return 1.0 if sa == sb else 0.0
    inter = len(sa & sb)
    union = len(sa | sb)
    return inter / union if union else 0.0


class Deduplicator:
    """Tracks seen URLs + content checksums; flags exact + near duplicates."""

    def __init__(self, *, near_threshold: float = 0.90) -> None:
        self._seen_urls: set[str] = set()
        self._seen_checksums: set[str] = set()
        self._contents: list[str] = []          # kept for near-dup comparison
        self._near_threshold = near_threshold

    def seed(self, urls: set[str], checksums: set[str]) -> None:
        self._seen_urls |= urls
        self._seen_checksums |= checksums

    def is_duplicate_url(self, url: str) -> bool:
        return url in self._seen_urls

    def is_duplicate_content(self, markdown: str) -> tuple[bool, str]:
        """Return (is_dup, reason). Checks exact checksum then near-duplicate."""
        checksum = normalized_content_checksum(markdown)
        if checksum in self._seen_checksums:
            return True, "checksum"
        for existing in self._contents:
            if jaccard(markdown, existing) >= self._near_threshold:
                return True, "near_duplicate"
        return False, ""

    def register(self, url: str, markdown: str) -> None:
        self._seen_urls.add(url)
        self._seen_checksums.add(normalized_content_checksum(markdown))
        self._contents.append(markdown)


__all__ = ["Deduplicator", "normalized_content_checksum", "jaccard"]
