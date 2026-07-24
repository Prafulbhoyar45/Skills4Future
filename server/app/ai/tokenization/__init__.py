"""Provider-independent tokenization (LLD §6 tokenizer).

A lightweight, dependency-free token estimator + context-budget enforcement. A precise
tokenizer (e.g. tiktoken/provider tokenizers) can replace the estimator behind this same
interface later — call sites are unaffected (provider independence).
"""

from __future__ import annotations

_CHARS_PER_TOKEN = 4  # standard rough estimate; replaced by exact tokenizer later


class Tokenizer:
    def count(self, text: str) -> int:
        return max(1, (len(text) + _CHARS_PER_TOKEN - 1) // _CHARS_PER_TOKEN)

    def fits(self, text: str, *, budget: int) -> bool:
        return self.count(text) <= budget

    def truncate_to_budget(self, text: str, *, budget: int) -> str:
        max_chars = budget * _CHARS_PER_TOKEN
        return text if len(text) <= max_chars else text[:max_chars]


__all__ = ["Tokenizer"]
