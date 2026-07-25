# Final Production Completion Report

**Date:** 2026-07-24 · **Design and plan only.** Verified untouched at close: 335 embeddings, 1
active version (v3), 131 active chunks, 1 distinct embedding model, runtime still
`gemini/gemini-embedding-001`. Tests 196 passed, ruff clean.

## TASK 7 — Migration simulation results

Executed with **bge-m3 via Ollama** — the only alternative embedder available in this environment —
against the real 131-chunk corpus, read-only.

### The five required questions (grounding threshold 0.35)

| Question | top-1 | Separation | Gate | Correct source |
|----------|------:|-----------:|:----:|----------------|
| What is Skills4Future? | 0.7167 | +0.0285 | PASS | **#1** ✅ |
| What does the curriculum cover? | 0.5176 | +0.0095 | PASS | mid-document fragment ⚠️ |
| What is the Student Development Program? | 0.5897 | **+0.0002** | PASS | **#4** — FDP took #1/#2 ⚠️ |
| What are the internship phases? | 0.5642 | +0.0120 | PASS | internship docs ⚠️ |
| Who are the partners? | 0.5026 | +0.0530 | PASS | **#1** ✅ |

All five cleared the grounding gate — none would abstain. Two rank cleanly; three are weak, and
**score separation of +0.0002 between a Faculty and a Student document is effectively a tie.**

*(SDP appears in exactly 1 chunk vs FDP in 3 — partly the known coverage gap the staged Priority-1
terminology fix addresses, not solely an embedder fault. With `rerank_top_k=6`, the #4 chunk still
reaches the prompt.)*

### Multilingual retrieval against an English corpus

| Query | Lang | top-1 | Overlap@5 vs EN | Gate |
|-------|:----:|------:|----------------:|:----:|
| स्किल्स4फ्यूचर क्या है? | hi | 0.5675 | 80% | PASS |
| સ્કિલ્સ4ફ્યુચર શું છે? | gu | 0.5709 | 80% | PASS |
| इंटर्नशिप के चरण क्या हैं? | hi | 0.5418 | 40% | PASS |
| ઇન્ટર્નશિપના તબક્કા શું છે? | gu | 0.4866 | 40% | PASS |

Genuine Hindi and Gujarati cross-lingual retrieval, verified by execution.

### What TASK 7 could NOT verify, and why

**Citations and confidence were not verified for a migrated space.** Doing so requires KB v4 to
exist in the database, and the brief states *"Do NOT regenerate production embeddings yet."* Query
vectors from bge-m3 cannot be scored against v3's Gemini document vectors — that is the exact
cross-space comparison this whole design forbids.

What *is* established: the citation and confidence machinery was independently exercised today on
the current space — **6 citations, confidence 0.935, `answered`** — so the mechanism is proven. What
remains unverified is v4-specific behaviour, and Gate 2 of the migration plan exists precisely to
measure it before any user sees it.

## FINAL DECISION

### 1. Is Gemini still the correct long-term embedding provider?

**No — not on the free tier, which is the configuration that caused the outage.**

Evidence:
* Hard daily cliff, measured: `EmbedContentRequestsPerDayPerProjectPerModel-FreeTier`, limit 1000 →
  100% of queries abstain.
* **No proactive quota signal at all** — measured: Gemini returns no rate-limit headers, so
  exhaustion is undetectable until a call fails. Groq, by contrast, reports
  `x-ratelimit-remaining-tokens` on every response.
* Most expensive of the viable candidates on the paid tier ($0.15/M vs $0.02/M).

Gemini **paid** is technically fine and needs zero migration. But it stays the most expensive option
with the weakest observability, and remaining single-sourced is what made a routine benchmark run
into a day-long outage.

### 2. If not, which provider should replace it?

**OpenAI `text-embedding-3-small`**, with **Cohere `embed-v4.0`** as the second vendor.

| Reason | Evidence |
|--------|----------|
| **Natively 1536** — no truncation, same dimension as v3 | documented; matches measured `vector(1536)` |
| v3 and v4 coexist in one index → zero-downtime + instant rollback | measured: v1+v3 already coexist |
| 7.5× cheaper than Gemini | $0.02/M vs $0.15/M |
| No free-tier daily cliff | documented |
| Reports its own rate limits | documented |

**Not Voyage:** disqualified on the gate — 2048/1024/512/256, **no 1536**.
**Not bge-m3 as primary:** measured **2224 ms/query** would take the request from 834 ms to ~3.1 s
(3.7×), and 1024 dims breaks the coexistence property that makes rollback instant. It is genuinely
valuable as a **sovereign fallback** — zero quota, zero cost, offline, data never leaves the host —
but that requires per-space storage.

**Stated plainly:** OpenAI's *retrieval quality on this corpus is unmeasured* — no credential exists
here. The recommendation rests on hard architectural constraints measured from the live schema plus
documented specifications, and it is **conditional on Gate 2** of the migration plan.

### 3. What is the safest migration strategy?

Build **KB v4 offline → validate against v3 → activate atomically → keep v3 for rollback.**

Safe because: v4 is invisible until activated; validation happens with zero user exposure; the
switch is one transaction; rollback is one transaction plus a restart with no data restored; and
boot validation refuses any replica whose embedding space disagrees with the active KB. The
migration changes **the embedding space and nothing else** — chunks, metadata, prompts, retrieval
and the graph are copied or untouched, so any measured difference is attributable to the embedder.

### 4. What are the costs and risks?

| Cost | Measured |
|------|---------:|
| Embedding 131 chunks (28,639 tokens) | **$0.00057** |
| Validation (295 questions) | ~$0.0001 |
| Storage added | ~800 KB (+39% of a 4.5 MB table) |
| Wall clock | ~25–60 s embedding; ~5 min validation |
| Engineering | **1–2 days** |

| Risk | Mitigation |
|------|------------|
| v4 ranks worse than v3 | Gate 2 blocks cutover — no user exposure |
| Weak score separation | Explicit ≥0.01 separation gate, learned from bge-m3's +0.0002 |
| Mixed-space window during rollout | Boot validation refuses mismatched replicas |
| Rollback returns us to the Gemini quota | Confirm Gemini has daily quota before rolling back |
| New vendor becomes the new single point | Add Cohere as a validated second space |

**The dominant risk is not cost or effort — both are negligible — it is silently worse retrieval.**
Hence seven validation gates rather than a fast cutover.

### 5. Can the platform become permanently independent of a single embedding vendor without changing its architecture?

**Yes within a fixed embedding dimension; no across dimensions. The boundary is precise and worth
adopting as policy.**

* **Inside 1536** (Gemini, OpenAI 3-small/3-large, Cohere v4): full independence. Adding a provider
  is **one adapter class (~40 lines) plus one allow-list entry**. No change to LangGraph, retrieval,
  chunking, prompting, the API, the frontend, or any existing KB version. The `EmbeddingProvider`
  port and the config-driven factory already exist — the abstraction was there; only the second
  implementation was missing.

* **Outside 1536** (bge-m3 @1024, Voyage @2048/1024): **not without a data-layer change.**
  `vector(1536)` plus a single HNSW index permits exactly one live embedding space. Supporting a
  second requires a second column or a table per space — a schema change, not an architecture
  redesign, but real work that must be chosen deliberately.

**Recommendation: adopt 1536 as the platform's embedding-space contract.** Vendor independence then
costs one adapter, and no architectural change is ever required to switch vendors again.

## Deliverables

| Report | Contents |
|--------|----------|
| `EMBEDDING_INDEPENDENCE_REPORT.md` | TASK 1 — dependency audit + graph; independence boundary |
| `EMBEDDING_PROVIDER_COMPARISON.md` | TASK 3 — measured vs documented, strictly separated |
| `EMBEDDING_PROVIDER_SCORECARD.md` | TASK 4 — weighted scorecard and ranking |
| `VECTOR_SPACE_GOVERNANCE.md` | TASK 2 + 8 — embedding-space abstraction, provider governance |
| `KB_V4_MIGRATION_PLAN.md` | TASK 5 + 6 — phases, gates, measured effort |
| `ZERO_DOWNTIME_MIGRATION.md` | TASK 5 — cutover and rollback runbook |
| `FINAL_PRODUCTION_COMPLETION_REPORT.md` | TASK 7 + final decision |

## Compliance

| Constraint | Status |
|------------|:------:|
| Do NOT regenerate production embeddings | ✅ 335 embeddings, unchanged |
| Do NOT change production runtime | ✅ still `gemini/gemini-embedding-001` |
| Do NOT modify retrieval / prompts / APIs / frontend | ✅ untouched |
| Architecture, RAG, KB, vector DB, chunking frozen | ✅ untouched |
| Design and plan only | ✅ no schema applied, no v4 created |

## Recommended next step

Provision an OpenAI credential on the **production** profile plus a **separate benchmark key**, then
execute Phase 0. Until then the platform remains dependent on the Gemini daily quota — the single
remaining production limitation, and the one this plan exists to remove.
