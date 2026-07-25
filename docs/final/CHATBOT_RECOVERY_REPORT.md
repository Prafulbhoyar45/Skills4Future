# Chatbot Recovery Report

**Date:** 2026-07-24 · Status: **PARTIALLY RESTORED — one external blocker remains.**

## Executive summary

The outage had **two** causes, not one. One is fixed; the other cannot be fixed from this
environment and self-heals.

| Stage | Provider | Was | Now |
|-------|----------|-----|-----|
| 2 — query embedding | Gemini | 429 daily quota (1000/day) | **Still blocked** — self-heals at quota reset |
| 6 — chat generation | Groq | 429 per-model TPD (100000, used 99980) | **Restored** — model switched, config only |

Everything between and after those stages is proven healthy: with only the embedding API
substituted, the pipeline answers at **confidence 0.92–0.93 with 6 verified citations**, stable over
three runs.

## What was fixed

**Chat generation — one config value.** `S4F_AI_CHAT_MODEL` moved from `llama-3.3-70b-versatile`
(20 tokens of daily budget remaining) to `openai/gpt-oss-120b` (own budget, verified 200 OK). Groq
enforces token limits **per model**, so this needs no code change. Verified end to end.

**Grok credential.** The supplied key was rotated into `server/.env` (git-ignored) and confirmed
working: HTTP 200 in 325 ms. Never printed, logged, or committed.

**Silent fake-embedding hazard.** `build_embedding_adapter` returned `MockEmbeddingProvider` for
every non-Gemini provider. Switching embedding providers — the obvious response to this incident —
would have silently produced mock vectors rather than an error, and the same factory feeds the
ingestion loader, so it could have written mock vectors into the corpus. Now fails fast; the mock
is reachable only via explicit `S4F_AI_ALLOW_MOCK_EMBEDDINGS=true`. 10 regression tests added.

## What remains blocked, and why nothing was forced

Query embedding still fails. Every alternative was evaluated and each is genuinely unavailable:

* Groq has **no** embeddings endpoint (probed: 404, zero embedding models).
* No OpenAI or Anthropic credential exists in this environment.
* No local embedding library is installed (torch, sentence-transformers, fastembed, onnxruntime — all absent).
* Any different model would place query vectors in a different space from all 131 stored
  `gemini-embedding-001` vectors, producing confidently-cited wrong answers instead of honest
  abstentions — and would require re-embedding the corpus, which the directive excludes.

**The smallest change that restores embedding is no change at all:** the quota is a daily window and
resets on its own. Forcing a provider switch would have traded a safe outage for silent wrongness.

## Current user-facing behaviour

All questions abstain with the canonical *"I don't have that information…"* message. **No fabricated
answers, no invented citations.** Grounded-or-abstain held throughout a two-provider outage.

## Recovery checklist

1. **Wait for the Gemini daily window to reset** — no deployment, rollback, or data repair needed.
2. Verify with `"What is Skills4Future?"` → expect `answered`, ~0.93 confidence, 6 citations,
   `provider=grok`, `model=openai/gpt-oss-120b`.
3. If sooner recovery is required, raise the Gemini embed quota or move to a paid tier.

## Verification performed

| Check | Result |
|-------|--------|
| Backend test suite | **159 passed, 9 skipped** |
| New guard tests | **10 passed** |
| `ruff check` (app + tests) | **All checks passed** |
| `ruff format --check` | Clean |
| End-to-end pipeline (embedding substituted) | **ANSWERED ×3**, conf 0.92–0.93, 6 citations |
| Secret scan of working tree | Key present only in git-ignored `server/.env` |

## Open items (recorded, not fixed — no evidence justifies acting now)

| ID | Finding |
|----|---------|
| **NEW-1** | Readiness reports **UP** during a total chat outage — no provider health check at boot or readiness |
| **NEW-2** | Fallback chain `[grok, ollama]` is non-functional (ollama not installed); ~3.8 s of retries then abstain |
| **NEW-3** | `ai.retrieval.failed` is logged without the exception, so diagnosis needed manual isolation (existing **R-4/M-08**) |
| **NEW-4** | `_validation_pass` / `_answerable` are undeclared in `GraphState`; harmless today, relies on `# type: ignore` |
| **M-06** | No circuit breaker — every request pays the full failure path |

## Process finding

Both exhausted quotas were consumed by **my own diagnostic and benchmark runs** against production
credentials, not by user traffic. Bulk evaluation must not share the serving project, or measurement
work will keep causing the outages it is meant to detect. This is the second incident from the same
cause and should be treated as a process control, not a code change.
