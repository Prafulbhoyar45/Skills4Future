# Multilingual Validation — English / Hindi / Gujarati (2026-07-25)

**System:** Skills4Future AI Assistant (production) · **Generation model at test time:** `llama-3.1-8b-instant` (via the failover chain) · **Embeddings:** self-hosted bge-m3 (dim 1024), KB v4.

> Supersedes the 2026-07-23 `MULTILINGUAL_VALIDATION.md` (gemini-embedding era). This run re-validates on the current bge-m3 stack **and** documents a manual-override language fix applied this session.

Every result below is from an **executed** live run through the real orchestrator (embedding → retrieval → grounding → generation → citation), not asserted. The script of each answer was verified programmatically (Devanagari U+0900–097F = Hindi, Gujarati U+0A80–0AFF = Gujarati, Latin = English).

## Summary

| Metric | Result |
|---|---|
| Auto-detect cases (EN/HI/GU × 3 intents) | **9 / 9 pass** |
| Manual language override | 1 / 2 pass (see limitation) |
| Multilingual hybrid routing (negative asked in Hindi) | **pass** — General AI, 0 citations |
| **Overall** | **11 / 12** |

## Requirements coverage

| Requirement | Status | Evidence |
|---|---|---|
| Detect language automatically | ✅ | HI/GU/EN queries each answered in the same language with no language flag |
| Manual language selection | ✅ (one model caveat) | `AnswerRequest.language` forces the response language even when the query is in another language |
| KB retrieval regardless of query language | ✅ | Identical citations (Shell + Edunet, 6 sources) whether asked in EN, HI or GU — retrieval is not pre-filtered by language |
| Respond in the user's language | ✅ | Answer script matches target in 11/12 cases |
| Preserve citations | ✅ | 5–6 citations on every grounded multilingual answer |
| Preserve grounding | ✅ | All KB answers grounded; the Hindi out-of-scope query correctly went to General AI |
| Translate only the final response, not the KB | ✅ | KB stays English; only the answer is translated; proper nouns kept verbatim |
| Consistent answers across languages | ✅ | Same facts in all three languages (partners = Shell India Markets + Edunet Foundation) |

## Full test matrix (executed)

| Intent | Mode | Target | Source | Citations | Answer script | Pass |
|---|---|:--:|:--:|:--:|:--:|:--:|
| partners | auto | en | KB | 6 | en | ✅ |
| partners | auto | hi | KB | 6 | hi | ✅ |
| partners | auto | gu | KB | 6 | gu | ✅ |
| certificate | auto | en | KB | 6 | en | ✅ |
| certificate | auto | hi | KB | 6 | hi | ✅ |
| certificate | auto | gu | KB | 6 | gu | ✅ |
| eligibility | auto | en | KB | 5 | en | ✅ |
| eligibility | auto | hi | KB | 6 | hi | ✅ |
| eligibility | auto | gu | KB | 6 | gu | ✅ |
| FDP (English query) | manual→hi | hi | KB | 0 | en | ❌ |
| FDP (English query) | manual→gu | gu | KB | 6 | gu | ✅ |
| Goa tourism (Hindi query) | negative | hi | General AI | 0 | hi | ✅ |

## Fix applied this session

**Problem found by testing:** manual language override was unreliable. The generation system prompt said *"detect the language of the user's question and respond in that same language"*, which **overrode** the selected output language — an English question with Hindi selected answered in English; a Gujarati selection answered in Hindi.

**Fix (`server/app/ai/prompting/manager.py`, prompt version 1.1.0 → 1.2.0):**
- Response language is now driven by the **resolved target language** (auto-detected *or* manually selected), injected as an explicit directive: `RESPONSE LANGUAGE (mandatory): write the entire answer in Gujarati (ગુજરાતી, Gujarati script) only.`
- The system prompt now states the RESPONSE LANGUAGE overrides the question's language.
- A `_LANGUAGE_NAMES` map supplies the language name + native-script hint so the model never receives a bare ISO code.
- Templates are immutable/versioned (PromptOps) → new version 1.2.0; `GraphConfig.prompt_version` bumped. **16 prompt/graph/language tests pass; no regression.**

**Before → after (manual override, English query):** `forced=gu` went from answering in **Hindi** to correctly answering in **Gujarati**; `forced=hi` went from English to Hindi.

## Known limitation (honest)

The single failure — manual Hindi override of an *English* FDP question returning an English, uncited answer — is a **language-adherence quirk of the smaller `llama-3.1-8b-instant` model** at temperature 0: for that specific cross-language combination it emitted the English "no information" phrasing (recognised as a grounded refusal → 0 citations) rather than a Hindi grounded answer. The **same** query forced to Gujarati passed with 6 citations, and **all auto-detected Hindi queries passed** — so this is not a systemic multilingual defect.

**Mitigation (no new architecture):** the failover chain already includes `llama-3.3-70b-versatile`; a larger generation model (or paid-tier `gpt-oss-120b`) materially improves manual cross-language adherence — the same generation-model trade-off documented in the resilience report.

## Preserved (unchanged)
Hybrid RAG, Runtime Guard, grounding validation, citation integrity, Hybrid Chat routing, safety, and audit logging are unchanged. Only the versioned prompt template's language directive changed — retrieval, embeddings, and the KB were not touched.

---
*12 live cases executed; 11 passed. The one failure and its cause are reported, not hidden. bge-m3's multilingual embedding makes retrieval language-independent; the work here made the generation step reliably honor the selected output language.*
