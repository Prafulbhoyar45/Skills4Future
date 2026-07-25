# Embedding Provider Comparison

**Date:** 2026-07-24

> **Evidence discipline.** This environment has credentials for **Gemini only** (quota-exhausted)
> and a local **Ollama/bge-m3**. Therefore:
> * **MEASURED** = executed here. Only `bge-m3` could be measured end-to-end.
> * **DOCUMENTED** = vendor/public specification, retrieved 2026-07-24, cited below.
> * **NOT MEASURABLE HERE** = no credential. No quality number is invented for these.
>
> Gemini's own query-side latency and quality could **not** be re-measured — its daily quota is
> exhausted, which is the very problem under study. Any claim that a provider beats Gemini on
> retrieval quality would be unfounded, and none is made.

## The decisive constraint, measured first

```
embeddings.vector = vector(1536)      ix_embeddings_vector_hnsw = hnsw(vector_cosine_ops)
```

A provider that cannot emit **exactly 1536** dimensions cannot enter the existing column or index.
This eliminates candidates before any quality discussion.

| Provider / model | Dimensions | 1536? | Source |
|------------------|-----------|:-----:|--------|
| Gemini `gemini-embedding-001` | 3072, Matryoshka | ✅ (in use at 1536) | measured in DB |
| OpenAI `text-embedding-3-small` | **1536 native** | ✅ | documented |
| OpenAI `text-embedding-3-large` | 3072, `dimensions` param | ✅ | documented |
| Cohere `embed-v4.0` | 256 / 512 / 1024 / **1536** | ✅ | documented |
| Voyage `voyage-3.5` | 2048 / 1024 / 512 / 256 | ❌ **no 1536** | documented |
| `bge-m3` (Ollama, local) | **1024 fixed** | ❌ | **measured** |

## MEASURED — bge-m3 on the real corpus (131 active chunks)

Read-only simulation; nothing written to production.

| Metric | Result |
|--------|--------|
| Dimensions | **1024** (blocks the 1536 column) |
| Vector norm | 1.0000 (pre-normalized) |
| Corpus embedding | **21.8 s** for 131 chunks (168 ms/chunk, batch 16) |
| **Query latency (warm, GPU)** | **median 2224 ms** (2197–2290) |
| Runtime placement | 100% GPU, 664 MB resident |
| Cost | $0 |

### Retrieval — the five required questions (grounding threshold 0.35)

| Question | top-1 | sep (1−2) | Gate | Correct source at rank |
|----------|------:|----------:|:----:|------------------------|
| What is Skills4Future? | 0.7167 | +0.0285 | PASS | **#1** ✅ |
| What does the curriculum cover? | 0.5176 | +0.0095 | PASS | mid-document fragment ⚠️ |
| What is the Student Development Program? | 0.5897 | +0.0002 | PASS | **#4** — FDP took #1 and #2 ⚠️ |
| What are the internship phases? | 0.5642 | +0.0120 | PASS | internship docs, but "submission process" #1 ⚠️ |
| Who are the partners? | 0.5026 | +0.0530 | PASS | **#1** ✅ |

**Correction to my own first pass:** an earlier run reported `hit@1=True` for all five. That used a
permissive keyword matcher — "Program" matched the *Faculty* Development Program for the *Student*
question. The corrected inspection above is the accurate result.

Two honest qualifiers on the weak rows:
* SDP appears in exactly **1** chunk versus FDP in **3** — a known knowledge-coverage gap (the
  staged Priority-1 terminology fix), not solely an embedder fault.
* `rerank_top_k=6`, so a correct chunk at #4 still reaches the reranker and the prompt.

**Score separation is the real concern:** +0.0002 between a Faculty and a Student document is a
coin-flip, and four of five questions cluster within ~0.02. Ranking is fragile.

### Multilingual — cross-lingual retrieval against an English corpus

| Query | Lang | top-1 | Overlap@5 vs EN | Gate |
|-------|:----:|------:|----------------:|:----:|
| स्किल्स4फ्यूचर क्या है? | hi | 0.5675 | **80%** | PASS |
| સ્કિલ્સ4ફ્યુચર શું છે? | gu | 0.5709 | **80%** | PASS |
| इंटर्नशिप के चरण क्या हैं? | hi | 0.5418 | 40% | PASS |
| ઇન્ટર્નશિપના તબક્કા શું છે? | gu | 0.4866 | 40% | PASS |

Genuine Hindi and Gujarati capability: every cross-lingual query cleared the grounding gate against
an English-only corpus. This is the one multilingual claim in this document backed by execution.

## DOCUMENTED — specifications and pricing (retrieved 2026-07-24)

| Provider / model | Dims | Price / 1M tokens | Multilingual | Notes |
|------------------|-----:|------------------:|--------------|-------|
| Gemini `gemini-embedding-001` | 3072→1536 | **$0.15** (batch $0.075) | yes | Free tier ~1–1.5k req/day |
| OpenAI `text-embedding-3-small` | **1536** | **$0.02** (batch $0.01) | yes | Cheapest; native 1536 |
| OpenAI `text-embedding-3-large` | 3072→1536 | $0.13 (batch $0.065) | yes | Higher quality tier |
| Cohere `embed-v4.0` | →**1536** | $0.12 | **100+ languages** | Multimodal, 128k context |
| Voyage `voyage-3.5` | 2048/1024/512/256 | ~$0.06 | yes | **No 1536** |
| `bge-m3` local | 1024 | **$0** | yes (measured) | Self-hosted |

## Cost is not a differentiator at this scale — measured

Active corpus: **114,554 characters ≈ 28,639 tokens**.

| Provider | Full corpus re-embed | Per 1,000 queries |
|----------|---------------------:|------------------:|
| Gemini | $0.0043 | $0.0018 |
| OpenAI 3-small | **$0.0006** | $0.0002 |
| OpenAI 3-large | $0.0037 | $0.0016 |
| Cohere v4 | $0.0034 | $0.0014 |
| bge-m3 | $0 | $0 |

**Migrating the entire knowledge base costs less than one cent with any vendor.** Cost should not
drive this decision; availability, latency and dimension compatibility should.

## Latency budget — why bge-m3 fails as the runtime embedder

Measured healthy request today: `retrieval_ms 39.86` + `generation_ms 787.09` = **834 ms** total.

| Runtime embedder | Added | New total | Change |
|------------------|------:|----------:|-------:|
| Current (Gemini, when in quota) | — | 834 ms | baseline |
| **bge-m3 local** | **+2224 ms** | **~3058 ms** | **3.7×** |

bge-m3 already runs 100% on GPU here, so this is not a hardware-provisioning fix at this scale.

## Reliability and enterprise maturity

| | Gemini free | Gemini paid | OpenAI | Cohere | bge-m3 local |
|---|---|---|---|---|---|
| Hard daily cliff | **~1000 req/day (observed)** | no | no | no | none |
| Proactive quota headers | ❌ none (measured) | ❌ | ✅ | ✅ | n/a |
| Failure mode | total outage | billing | billing | billing | local capacity |
| Vendor lock-in | space-specific | space-specific | space-specific | space-specific | none |
| Data residency | vendor | vendor | vendor | vendor | **fully local** |

Gemini's lack of any proactive quota signal is measured, not assumed: it emits **no** rate-limit
headers, so exhaustion is only discoverable when a call fails — which is precisely how the outage
became a surprise.

## Sources

- [New embedding models and API updates | OpenAI](https://openai.com/index/new-embedding-models-and-api-updates/)
- [text-embedding-3-small guide (dimensions & pricing)](https://tokenmix.ai/blog/text-embedding-3-small-developer-guide-2026)
- [voyage-3.5 and voyage-3.5-lite | Voyage AI](https://blog.voyageai.com/2025/05/20/voyage-3-5/)
- [Embed v4.0 specs | Vercel AI Gateway](https://vercel.com/ai-gateway/models/embed-v4.0)
- [Cohere embed-v4.0 specs, MTEB and cost](https://www.pythonalchemist.com/embeddings/cohere-embed-v4)
- [Gemini Developer API pricing | Google](https://ai.google.dev/gemini-api/docs/pricing)
- [gemini-embedding-001 dimensions & pricing guide](https://tokenmix.ai/blog/gemini-embedding-001-dimensions-pricing-guide-2026)
