# Chat Routing Flow

**Date:** 2026-07-25

## The flow

```
User question
    │
    ▼
Embedding-space guard  ──(mismatch)──► REFUSE (never falls back — misconfiguration, not coverage)
    │ compatible
    ▼
Embed query (self-hosted bge-m3)
    │
    ▼
Vector search (pgvector, active KB version)
    │
    ▼
Grounding gate ──► Prompt ──► Generation ──► Faithfulness ──► Citation ──► Confidence
    │
    ├─ ANSWERED (grounded)  ─────────────────────► source = knowledge_base, citations shown
    │
    └─ ABSTAINED
          │
          ├─ reason ∈ {no_context, low_grounding, low_confidence}  AND hybrid enabled
          │       │
          │       ▼
          │   General-AI generation (same ProviderRouter, general-knowledge system prompt)
          │       │
          │       ├─ text produced ─► source = general_ai, NO citations, NO refusal
          │       └─ provider fails ─► original abstention (safe message)
          │
          └─ reason ∈ {unsafe, out_of_scope, unfaithful, provider_unavailable}
                  └─► REFUSE (unchanged) — never answered from general knowledge
```

## Decision table

| Graph result | Reason | Hybrid | Final | Source | Citations |
|--------------|--------|:------:|-------|--------|:---------:|
| ANSWERED | — | any | KB answer | knowledge_base | yes |
| ABSTAINED | no_context | on | general answer | general_ai | **no** |
| ABSTAINED | low_grounding | on | general answer | general_ai | **no** |
| ABSTAINED | low_confidence | on | general answer | general_ai | **no** |
| ABSTAINED | unfaithful | on | refusal | knowledge_base | no |
| ABSTAINED | out_of_scope | on | refusal | knowledge_base | no |
| ABSTAINED | unsafe | on | **refusal** | knowledge_base | no |
| ABSTAINED | provider_unavailable | on | refusal | knowledge_base | no |
| ABSTAINED | any coverage | **off** | refusal | knowledge_base | no |

## No user decision

Routing is fully automatic. The user never chooses "Knowledge Base" vs "General AI"; the source is
decided by whether the KB could ground an answer, and surfaced afterward as a badge.

## Automatic mixed-conversation switching (verified)

A single session, no configuration between turns:

```
"What is Skills4Future?"            → knowledge_base (6 citations)
"What is the capital of France?"    → general_ai (0 citations)
"Write a Python prime function."    → general_ai (0 citations)
"Who is eligible for internships?"  → knowledge_base (6 citations)
```

Each turn is routed independently; the system moves between KB and General AI with no user action.

## Observability

Every turn's `ai.query.completed` diagnostic record now carries `answer_source`. The fallback emits
`ai.hybrid.general_ai_answer` (with the triggering reason, provider and model),
`ai.hybrid.fallback_unavailable`, or `ai.hybrid.fallback_failed`. No query text, no secrets.

## Streaming path

The SSE `metadata` event now includes `answer_source`, so the streamed UI badges the answer as it
completes. The non-streaming `POST /api/v1/chat` response carries `answer_source` directly.
