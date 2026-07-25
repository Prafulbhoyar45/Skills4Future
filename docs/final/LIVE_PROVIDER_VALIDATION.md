# PAT-1 · Live Provider Validation

**Date:** 2026-07-24 · **Status: ⚠️ PARTIAL** — platform-side verification passed; the embedding
provider could not be exercised.

## PAT-1 gate: credential inventory

**Verified by execution.** No production credentials were supplied with this directive; the
inventory below is what exists in the environment.

```
embedding provider : gemini/gemini-embedding-001
generation provider: grok/openai/gpt-oss-120b
credential profile : development
gemini key         : present
openai key         : ABSENT
grok key           : present
benchmark keys     : gemini=ABSENT  grok=ABSENT
```

## Live provider probes

| Provider | Role | Result | Class |
|----------|------|--------|-------|
| Gemini `gemini-embedding-001` | embedding | **FAIL — `ResourceExhausted` (429)** | Verified by execution |
| OpenAI `text-embedding-3-small` | embedding | **unusable — no credential** | Verified by execution |
| Groq `openai/gpt-oss-120b` | generation | **200 OK**, `x-ratelimit-remaining-tokens: 7924/8000` | Verified by execution |

The embedding provider has now been probed **four times** across this certification cycle, hours
apart. Every attempt was rejected on the free-tier daily quota (`limit: 1000`).

**Consequence:** PAT-1 cannot be completed as written. "Configure production credentials" presumes
credentials that do not exist here, and the two paragraphs below record what *was* verifiable.

## What passed — platform-side verification

| Check | Result | Class |
|-------|--------|-------|
| Startup / boot validation | passes on the valid configuration | Verified by execution |
| Provider selection | `gemini` embedding, `grok` generation resolved from config | Verified by execution |
| Embedding Space Contract | `gemini:gemini-embedding-001@1536/cosine/l2#1 [e5f577f324510cd7]` matches active KB v3 | Verified by execution |
| Physical index compatibility | `vector(1536)` / `vector_cosine_ops` | Verified by execution |
| Runtime guard | passes on the compatible state; refuses on mismatch (PAT-4 case 4) | Verified by execution |
| Readiness | reports `is_ready=False` — correctly refuses to claim readiness | Verified by execution |
| Benchmark credential isolation | production refused, benchmark permitted, different keys bound | Verified by execution |

Readiness is worth calling out: with the embedding provider dead, the platform **does not report
itself ready**. That is the behaviour the redesign was built for, and it is holding.

## What is NOT VERIFIED

| Item | Reason |
|------|--------|
| Production embedding credential configured | Not supplied |
| Live embedding request | Quota exhausted; no alternative credential |
| Provider selection *exercised* against a live embedding call | Same |
| Benchmark credentials as real isolated keys | Only placeholder values available; the **mechanism** is proven, the **keys** are not real |

## Assessment

Everything the platform controls is verified. Everything that requires an external embedding
credential is not. No amount of configuration in this environment changes that — the gate is
procurement, not engineering.
