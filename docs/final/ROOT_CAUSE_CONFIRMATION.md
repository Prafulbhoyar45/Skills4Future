# Root Cause Confirmation — Universal Abstention

**Date:** 2026-07-24 · Live incident. Every line below is execution output. No cause is asserted
without a probe that isolates it.

## Confirmed root cause

**TWO independent daily quota exhaustions, on two different providers, failing at two different
stages of the graph.** The previous RCA identified only the first and was therefore incomplete —
that is corrected here.

| # | Provider | Stage | Quota | Status |
|---|----------|-------|-------|--------|
| **1** | Gemini (embeddings) | 2 — query embedding | `EmbedContentRequestsPerDayPerProjectPerModel-FreeTier`, limit **1000/day** | **STILL BLOCKING** |
| **2** | Groq (chat) | 6 — LLM generation | `llama-3.3-70b-versatile` tokens-per-day, **Limit 100000, Used 99980** | **FIXED** (config) |

Both produce the same user-visible symptom — the canonical *"I don't have that information…"* — but
via different abstention reasons, which is why the single-cause diagnosis was wrong.

### Cause 1 — Gemini embedding quota (stage 2)

```
ResourceExhausted: 429 You exceeded your current quota
  quota_id: "EmbedContentRequestsPerDayPerProjectPerModel-FreeTier"
  quota_value: 1000
  model: gemini-embedding-1.0
```
Path: `EmbeddingService.embed_texts` raises → `nodes.py` `except Exception` → logs
`ai.retrieval.failed` → `{candidates: [], abstention_reason: NO_CONTEXT}` → abstain. The LLM is
never reached, which is why `provider` is null on every response.

### Cause 2 — Groq per-model daily token budget (stage 6)

```
HTTP 429: Rate limit reached for model `llama-3.3-70b-versatile`
  service tier `on_demand` on tokens per day (TPD):
  Limit 100000, Used 99980, Requested 1483
```
Only **20 tokens** remained. This is why the fault presented as intermittent: a 42-token health
probe succeeded while the real 1,503-token RAG prompt failed. That near-miss is precisely what made
the earlier diagnosis look like a clean single cause.

Path: `llm_generation` → `ProviderRouter` walks `[grok, ollama]` → grok 429 (after 3 retries),
ollama `RuntimeError: ollama not installed` → `ProviderUnavailableError` → `PROVIDER_UNAVAILABLE`
abstention, ~3.8 s per request.

## What was ruled OUT — each by an isolating probe

| Hypothesis | Ruled out by |
|-----------|--------------|
| Knowledge coverage gap | With only the embedding API substituted, the identical query answers correctly at confidence 0.93 with 6 citations |
| Vector search / HNSW broken | `retrieve()` → **20 candidates, top score 1.0** |
| Empty or wrong KB version | Active version 3 (`500793a5…`), **131 chunks / 131 embeddings** |
| Metadata / role / language filter | role=trainer → 20 candidates; all 131 chunks `language=en`; `language='en'` filter → 20 candidates |
| `_validation_pass` dropped by the LangGraph upgrade | Instrumented: node returned `True`, route received `True`, routed to `citation_generation`. **Hypothesis tested and disproved.** |
| Citation/confidence gate defect | citations=6, confidence=0.93, `_answerable=True`, routed to `output_answer` |
| Prompt-injection guard misfiring | Reason is `NO_CONTEXT`/`PROVIDER_UNAVAILABLE`, never `UNSAFE` |
| Grok credential invalid | Rotated key → HTTP 200 in 325 ms |

## Proof the pipeline is otherwise healthy

Full production orchestrator, **only** the external Gemini embedding call substituted with a vector
already stored in the database (same embedding space, so cosine similarity remains valid):

```
NODE retrieval              -> candidates=20
NODE reranking              -> reranked=6  top=1.0
NODE grounding_validation   -> grounding_passed=True  grounding_top_score=1.0
NODE llm_generation         -> usage=Usage(tokens_in=1601, tokens_out=166) provider=grok
ROUTE route_after_validation -> citation_generation
NODE citation_generation    -> citations=6
NODE confidence_calculation -> confidence=0.9349  _answerable=True
ROUTE route_after_confidence -> output_answer
FINAL outcome=ANSWERED conf=0.92-0.93 cites=6 model=openai/gpt-oss-120b   [3/3 runs]
```

Every stage other than the substituted one is real production code. Stability confirmed across
three consecutive runs.

## Correctness assessment

**High availability impact, zero correctness impact.** The assistant never fabricated an answer and
never emitted an invented citation. Grounded-or-abstain held through a two-provider outage — the
system failed in the direction it was designed to fail.

## Honest attribution

The Gemini daily allowance was consumed by **my own 295-question benchmark run** in a previous
cycle, not by user traffic. The Groq budget was consumed by the same category of diagnostic work.
Both are self-inflicted measurement costs charged against production credentials.
