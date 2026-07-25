# C-3 · End-to-End Live Validation

**Date:** 2026-07-24 · **Status: ❌ NOT VERIFIED** · Blocked by external provider quota.

## Required outcome

Live end-to-end serving of five questions with a real embedding provider — no substitutions, no
injected vectors, no mocked embeddings — demonstrating embedding, retrieval, generation, citations
and confidence.

## Result: NOT VERIFIED

**No embedding provider is usable in this environment.** The instruction was explicit — *"If
credentials are unavailable, state NOT VERIFIED rather than claiming success."* That is the finding.

## Evidence

### Embedding providers

```
configured embedding provider : gemini/gemini-embedding-001
gemini key present            : True
openai key present            : False
GEMINI LIVE EMBED: FAIL ResourceExhausted
  429 You exceeded your current quota ...
  quota_id: EmbedContentRequestsPerDayPerProjectPerModel-FreeTier   limit: 1000/day
```

Probed **three times** during this certification cycle, hours apart. Every attempt rejected.

| Provider | Credential | Usable | Evidence |
|----------|:----------:|:------:|----------|
| Gemini `gemini-embedding-001` | present | ❌ | `ResourceExhausted` ×3 |
| OpenAI `text-embedding-3-small` | **absent** | ❌ | `openai key present: False` |
| Cohere / Voyage | absent | ❌ | no adapter, no credential |
| `bge-m3` (local, Ollama) | n/a | ❌ **not eligible** | 1024-dim; the KB occupies a 1536 Gemini space. Using it would violate Platform Embedding Contract v1 and require a schema change — explicitly out of scope |

### Live end-to-end attempt, real embedder, no substitution

```
outcome=abstained   reason=AbstentionReason.NO_CONTEXT   cites=0
```

### What IS live

```
GROK GENERATION: 200 | remaining tokens: 7924 / 8000
```

Generation works. The chain breaks at stage 2 — query embedding — so retrieval never runs and the
generation capability cannot be reached by a user query.

## The five required questions

| # | Question | Live result |
|---|----------|:-----------:|
| 1 | What is Skills4Future? | **NOT VERIFIED** |
| 2 | What is the Student Development Program? | **NOT VERIFIED** |
| 3 | What does the curriculum cover? | **NOT VERIFIED** |
| 4 | Who are the partners? | **NOT VERIFIED** |
| 5 | What are the internship phases? | **NOT VERIFIED** |

No result is reported for any of them, because none can be produced without fabricating evidence.

## Why prior "answered" demonstrations do not close this

Earlier reports show `answered`, confidence 0.92–0.95, 6 citations. Every one of those substituted a
**stored vector** for the embedding API call. That substitution is legitimate for isolating whether
retrieval, grounding, generation and citations work — and it proved they do — but it is explicitly
**not** acceptable as end-to-end evidence, and this report does not present it as such.

What the substitution establishes: stages 3–8 are healthy.
What it cannot establish: that a real user question can be embedded and answered.

## Behaviour under the block is correct

The platform abstains with `NO_CONTEXT` and zero citations. It does **not** fabricate an answer,
invent a citation, or return a stale result. The failure mode is safe. That is a genuine quality
result — but safe failure is not service.

## What would close C-3

Either path, then re-run the five questions live:

1. **Restore Gemini capacity** — paid tier or quota increase. No code change; the platform is already
   configured for it.
2. **Provision an OpenAI credential** and execute the KB v4 migration. The adapter, allow-list entry,
   settings and capability probe already exist; the migration spec is written.

Both are procurement actions. No engineering work in this repository can close C-3.

## Verification classification

| Claim | Class |
|-------|-------|
| Gemini quota exhausted | **Verified by execution** (×3) |
| No alternative embedding credential | **Verified by execution** |
| Generation provider live | **Verified by execution** |
| Live end-to-end serving | **NOT VERIFIED** |
| Five required questions | **NOT VERIFIED** |
| Retrieval/generation/citations (with substitution) | Verified by execution — **does not satisfy C-3** |
