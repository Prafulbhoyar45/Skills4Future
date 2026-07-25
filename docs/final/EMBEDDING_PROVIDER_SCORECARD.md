# Embedding Provider Scorecard

**Date:** 2026-07-24 · Scores are 0–5. Every cell is marked **M** (measured here) or **D**
(vendor-documented, retrieved 2026-07-24). No quality score is asserted for a provider that could
not be exercised — those cells read **n/a**, not a guess.

## Weighting — derived from the actual failure, not from a generic template

| Criterion | Weight | Why this weight |
|-----------|:------:|-----------------|
| **Dimension compatibility (1536)** | **gate** | Pass/fail. `vector(1536)` + one HNSW index; a mismatch forces a storage redesign |
| Availability / quota model | 25% | The sole cause of the outage: a hard daily cliff with no warning |
| Runtime query latency | 20% | Measured budget is 834 ms; a slow embedder dominates it |
| Retrieval quality | 20% | Answer correctness |
| Multilingual (EN/HI/GU) | 15% | Product requirement |
| Enterprise maturity / SLA | 10% | Five-year horizon |
| Cost | 10% | Measured <$0.01 to migrate on any vendor — deliberately low |

## Scorecard

| | Gemini `embedding-001` | OpenAI `3-small` | OpenAI `3-large` | Cohere `embed-v4` | Voyage `3.5` | bge-m3 local |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| **1536 capable** | ✅ **M** | ✅ **D** | ✅ **D** | ✅ **D** | ❌ **D** | ❌ **M** |
| Availability | 1 **M** (free) / 4 **D** (paid) | 4 **D** | 4 **D** | 4 **D** | 4 **D** | **5 M** |
| Query latency | n/a (quota) | n/a | n/a | n/a | n/a | **1 M** (2224 ms) |
| Retrieval quality | n/a | n/a | n/a | n/a | n/a | **3 M** (see below) |
| Multilingual EN/HI/GU | 4 **D** | 4 **D** | 4 **D** | **5 D** (100+) | 4 **D** | **4 M** |
| Enterprise maturity | 4 **D** | 5 **D** | 5 **D** | 4 **D** | 3 **D** | 2 **M** |
| Cost | 3 **D** ($0.15) | **5 D** ($0.02) | 3 **D** ($0.13) | 3 **D** ($0.12) | 4 **D** | **5 M** ($0) |
| **Verdict** | incumbent, quota-fragile | **RECOMMENDED** | quality reserve | vendor-diversity reserve | **DISQUALIFIED** (dims) | **sovereign fallback** |

`bge-m3` retrieval quality = 3, measured: all five questions cleared the 0.35 gate and cross-lingual
retrieval worked, but score separation was as low as **+0.0002** (Faculty vs Student Development
Program) and the correct SDP chunk landed at **#4**.

## Why the empty cells stay empty

Quality and latency for OpenAI, Cohere and Voyage are **not measurable in this environment** — no
credentials exist (`openai=False`, `anthropic=False`, verified). Gemini's own query latency and
quality could not be re-measured because its quota is exhausted, which is the problem being solved.

Publishing MTEB numbers here would be citing a leaderboard, not measuring this corpus, and would
give a false sense of validation. **The recommendation therefore rests on the two things that *are*
established: hard architectural constraints measured from the live schema, and documented vendor
specifications — with a mandatory measurement gate before cutover** (`KB_V4_MIGRATION_PLAN.md` §5).

## Ranking

1. **OpenAI `text-embedding-3-small`** — the only candidate that is natively 1536 (no truncation),
   cheapest by 7.5×, no daily cliff, mature. Drop-in: v3 and v4 coexist, rollback is a flag flip.
2. **Cohere `embed-v4.0`** — 1536 capable, strongest documented multilingual (100+ languages),
   useful as a second vendor so the platform is never single-sourced again.
3. **OpenAI `text-embedding-3-large`** — same API, `dimensions=1536`, 6.5× the price; hold in
   reserve if measurement shows 3-small under-separates on this corpus.
4. **Gemini `gemini-embedding-001` (paid)** — works and needs zero migration; most expensive, and
   uniquely offers **no proactive quota signal** (measured: no rate-limit headers).
5. **bge-m3 local** — not viable as the primary runtime embedder: **2224 ms/query** would make the
   request 3.7× slower, and 1024 dims breaks the coexistence property that makes rollback instant.
   Genuinely valuable as a **sovereign fallback** (zero quota, zero cost, offline, data stays local).
6. **Voyage `voyage-3.5`** — **disqualified on the gate**: no 1536 option.

## Decision rules that fall out of this

* **1536 is the platform's embedding-space contract.** Providers inside it cost one adapter class;
  providers outside it cost a storage redesign.
* **Never depend on a free tier for a runtime-critical dependency.** The outage was a quota cliff,
  not a technical failure.
* **Prefer a provider that reports its own budget.** OpenAI and Cohere expose rate-limit headers;
  Gemini does not, so exhaustion is only visible at the moment of failure.
