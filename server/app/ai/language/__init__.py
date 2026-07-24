"""Language services (LLD §6, SRS FR-1.3/1.4, EDD §15).

Detects the input language, resolves a locale, normalizes multilingual text, and routes
retrieval/generation to the right language. Translation is a PLACEHOLDER (no translation
model this phase). Detection is a lightweight, dependency-free heuristic with a seam for a
proper detector (e.g. fastText/CLD3) behind the same interface.

Language set is TBC (ARB OI-1); the default/fallback is English (EDD §15).
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

_DEFAULT = "en"

# Script-based hints for the heuristic detector (non-exhaustive; a real detector replaces it).
_SCRIPT_HINTS = {
    "CYRILLIC": "ru",
    "ARABIC": "ar",
    "HAN": "zh",
    "HIRAGANA": "ja",
    "KATAKANA": "ja",
    "HANGUL": "ko",
    "DEVANAGARI": "hi",   # Hindi (and other Devanagari languages)
    "GUJARATI": "gu",     # Gujarati
    "BENGALI": "bn",
    "GURMUKHI": "pa",     # Punjabi
    "TAMIL": "ta",
    "TELUGU": "te",
    "KANNADA": "kn",
    "MALAYALAM": "ml",
    "ORIYA": "or",
}


@dataclass(frozen=True)
class LanguageResult:
    language: str
    confidence: float


class LanguageDetector:
    """Heuristic detector: script hints + Latin default. Seam for a real model."""

    def detect(self, text: str) -> LanguageResult:
        for ch in text:
            if ch.isalpha():
                try:
                    name = unicodedata.name(ch).split(" ")[0]
                except ValueError:
                    continue
                for script, lang in _SCRIPT_HINTS.items():
                    if name.startswith(script):
                        return LanguageResult(lang, 0.6)
        return LanguageResult(_DEFAULT, 0.5)


class LocaleResolver:
    def resolve(self, language: str) -> str:
        return language.split("-")[0].lower() if language else _DEFAULT


class MultilingualNormalizer:
    def normalize(self, text: str) -> str:
        return unicodedata.normalize("NFC", re.sub(r"\s+", " ", text)).strip()


class TranslationPlaceholder:
    """PLACEHOLDER — translation via a model (not this phase, EDD §15)."""

    def translate(self, text: str, *, target: str) -> str:  # noqa: ARG002
        raise NotImplementedError("Translation model is a later enhancement")


class LanguageRouter:
    """Chooses the response language: explicit override → detected → default."""

    def __init__(self, detector: LanguageDetector | None = None) -> None:
        self._detector = detector or LanguageDetector()

    def route(self, text: str, *, override: str | None = None) -> str:
        if override:
            return override.split("-")[0].lower()
        return self._detector.detect(text).language


__all__ = [
    "LanguageDetector",
    "LanguageResult",
    "LocaleResolver",
    "MultilingualNormalizer",
    "TranslationPlaceholder",
    "LanguageRouter",
]
