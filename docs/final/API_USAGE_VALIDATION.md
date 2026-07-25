# API Usage Validation

**Date:** 2026-07-24 · Direct provider probes. No key is printed anywhere in this document.

## 1. Grok / Groq Cloud — chat generation

| Check | Result |
|-------|--------|
| Credential (rotated key) | **HTTP 200**, 325 ms, reply `OK`, 42 tokens |
| Endpoint | `https://api.groq.com/openai/v1` (OpenAI-compatible) |
| Models exposed | 15 |
| Embedding models | **0** |
| `POST /embeddings` | **404** `model_not_found` |

### Per-model daily token budgets (measured with a ~1.5k-token prompt)

| Model | Result |
|-------|--------|
| `llama-3.3-70b-versatile` *(previously configured)* | **429** — TPD **Limit 100000, Used 99980** |
| `openai/gpt-oss-120b` *(now configured)* | **200 OK**, 1581 tokens |
| `openai/gpt-oss-20b` | 200 OK, 1581 tokens |
| `llama-3.1-8b-instant` | 200 OK, 1545 tokens |

Budgets are **per model**, which is what makes the fix a config change rather than a code change.
Note the trap this created: with 20 tokens left, a small health probe returns 200 while every real
RAG request fails — the provider looks healthy under exactly the kind of check you would use to
test it.

## 2. Gemini — embeddings

| Check | Result |
|-------|--------|
| Credential | Valid (request is accepted, then quota-rejected) |
| `embed_content` | **429 ResourceExhausted** |
| Quota id | `EmbedContentRequestsPerDayPerProjectPerModel-FreeTier` |
| Limit | **1000 requests/day** |
| Model | `gemini-embedding-001` @ 1536 dims |
| Probes today | 2 — both rejected, at the start and end of this investigation |

## 3. Stored corpus compatibility

```
SELECT DISTINCT embed_model_version, vector_dims(vector) FROM embeddings;
  gemini:gemini-embedding-001 | 1536      (all 131 vectors)

embeddings.vector column type: vector(1536)
```

Any replacement embedder must emit **exactly 1536 dims** *and* share `gemini-embedding-001`'s vector
space. The second condition cannot be met by a different model at all — which is the whole reason
the embedding provider was left untouched.

## 4. No Gemini call remains outside embeddings

Traced, not assumed:

* `llm_provider = grok` → `ProviderRouter._chain()` = `[grok, ollama]` — Gemini absent from the chat path.
* Reranking is `HeuristicReranker` — local, no network call.
* `GeminiLLMAdapter` is still registered but unreachable in this configuration; probing it directly
  fails only because it is handed Groq's model name (`404 models/llama-3.3-70b-versatile is not
  found`) — confirming it is not used at runtime.

**Gemini's only live runtime call is `embed_content`.**

## 5. Verification questions — real production path

Run through the real orchestrator with the real Gemini embedder. The originating exception was
captured at the provider boundary, since the graph deliberately swallows it.

| # | Question | Outcome | Reason | Origin |
|---|----------|---------|--------|--------|
| 1 | What is Skills4Future? | abstained | NO_CONTEXT | `ResourceExhausted: 429` |
| 2 | What does the curriculum cover? | abstained | NO_CONTEXT | same (retry path) |
| 3 | What is the Student Development Program? | abstained | NO_CONTEXT | same |
| 4 | What are the internship phases? | abstained | NO_CONTEXT | same |
| 5 | Who is eligible for the AICTE virtual internship? | abstained | NO_CONTEXT | `ResourceExhausted: 429` |
| 6 | What is the Faculty Development Program? | abstained | NO_CONTEXT | `ResourceExhausted: 429` |
| 7 | What are the deliverables for the Data Analytics track? | abstained | NO_CONTEXT | `ResourceExhausted: 429` |
| 8 | How do I register for Skills4Future? | abstained | NO_CONTEXT | `ResourceExhausted: 429` |

**ANSWERED 0/8** — every one blocked at stage 2, cause identified per question.

> **Scope note, stated plainly:** the eight questions named in the directive were elided from the
> transcript by context compaction (it survives only as the token `VERIFY [8 questions]`). The set
> above is a reconstruction — the four questions named in the earlier debugging directive plus four
> covering documented KB domains. If the intended eight differed, the result would not change: the
> failure is at stage 2 and is question-independent.

## 6. Health and boot validation gap

```
check_readiness(include_database=True)
  -> status=UP   components: configuration=UP, database=UP
```

**Readiness reported UP throughout a 100% chat outage.** No provider is health-checked at boot or on
readiness. A load balancer would have kept routing traffic to a service that could not answer a
single question. Recorded as a finding; not fixed here, because a provider health check that issues
a live embedding call would itself consume the scarce quota, and designing that trade-off is outside
"restore production with the smallest change."
