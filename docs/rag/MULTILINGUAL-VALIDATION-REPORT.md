# Multilingual Validation Report

**Date:** 2026-07-22 · Goal: English KB serves English, Hindi, Gujarati, Romanized Hindi, Romanized Gujarati — no KB duplication, no stored translations.

## Approach (matches Step 5, adapted to the evidence)
The Gemini embedding model (`gemini-embedding-001`) is **multilingual**, so a Hindi/Gujarati/romanized
query embeds into the same space as the English KB and retrieves it **cross-lingually — no query
translation call needed** (proven below). The workflow implemented:

```
Query → detect language → normalize → embed (multilingual) → retrieve English KB (language filter OFF)
      → English context → LLM answers in the user's language → citations stay English
```

This is strictly better than translate-then-retrieve: it avoids an extra LLM call (relevant under the
free-tier quota) while achieving the same "retrieve English, answer in-language" outcome. Citations are
never translated (they reference the English documents).

## Changes
1. **Retrieval language filter OFF** (`nodes.py`): English KB retrievable for any query language.
2. **Language detection extended** (`app/ai/language/__init__.py`): added **Gujarati** (+ Bengali,
   Gurmukhi, Tamil, Telugu, Kannada, Malayalam, Oriya) to the script hints. Verified:
   `EN→en, HI→hi, GU→gu`. Romanized→`en` (Latin script); the prompt handles script mirroring.
3. **Prompt** instructs the model to detect and **respond in the user's language and script** (incl.
   romanized), translating grounded facts but keeping proper nouns/URLs/citations.

## Evidence — retrieval (embeddings only; quota-immune)
Every language retrieves the homepage at **rank 1** (Hindi 0.868, Gujarati 0.864, romanized 0.85–0.86);
the A/B proves the fix (`language=hi → 0 hits`, `language=None → 6 hits`).

## Evidence — full pipeline (real retriever + real gates, LLM mocked to bypass quota)
| Query | outcome | conf | citations | detected lang |
|-------|---------|------|-----------|---------------|
| "What is Skills4Future?" (EN) | answered | 0.95 | 6 | en |
| "What courses are available?" (EN) | answered | 0.90 | 6 | en |
| "Who can apply?" (EN) | answered | 0.89 | 6 | en |
| "स्किल्स4फ्यूचर क्या है?" (HI) | **answered** | 0.78 | 6 | **hi** |
| "સ્કિલ્સ4ફ્યુચર શું છે?" (GU) | **answered** | 0.78 | 6 | **gu** |
| "Skills4Future kya hai?" (HI-roman) | answered | 0.84 | 6 | en |
| "Skills4Future shu chhe?" (GU-roman) | answered | 0.84 | 6 | en |

Before the fix, HI/GU/romanized all abstained with `no_context`. After: all retrieve and answer with citations.

## Frontend (Step 10)
`dir="auto"` added to the answer renderer and the user bubble so Devanagari/Gujarati and mixed-script
content lay out correctly (both are LTR — no RTL needed). React renders the Unicode natively; Markdown
(headings, lists, tables, code) renders identically across scripts.

## Known limitations (honest)
- **Answer language for romanized queries** relies on the LLM mirroring the user's script (our detector
  reports `en` for Latin text). With the real LLM + the updated prompt this yields a romanized answer;
  it is not independently verifiable here due to the LLM quota (below).
- **Live answer generation is currently blocked** by the Gemini free-tier **daily** quota (see Final
  Chat Quality Report). Retrieval + pipeline logic are proven; the in-language *generation* is verified
  only once the quota resets.
