# Knowledge Base Verification — 2026-07-25

Verifies every visible prompt is grounded in the current KB and reports KB health.

## Every displayed prompt is grounded (0 removed)
All 20 displayed prompts (5 chips + 12 cards + 3 unique follow-ups) returned
`answer_source=knowledge_base` with citations on the live pipeline — full table in
`CHATBOT_VALIDATION_REPORT.md`. **No visible prompt failed; nothing was removed this cycle.**

This is consistent with the earlier KB audit that already removed the two ungroundable prompts
("How long is the internship?", "What does the AI/ML track teach?") and replaced them with verified ones.

## KB health (from `/analytics/health`, executed as admin)
| Component | Status |
|---|---|
| Knowledge base | active_version = **4**, embedding_space `75f69d0ad7c0368c` |
| Vector store | ok, **466 vectors** |
| Embedding provider | **ollama / bge-m3** (dim 1024), model present |
| Database | ok |

## KB version integrity (Playwright, executed)
"answers are attributed to exactly one active KB version" → **pass**: every citation on a grounded answer
shares a single `kb_version_id`; no answer mixes versions (rollback integrity holds).

## Grounding contract (executed)
- Grounded answers always carry citations (verified across 20 prompts).
- Abstentions/refusals always carry **0** citations (verified: injection, provider_unavailable).
- General-AI (out-of-KB) answers carry **0** citations and are labelled non-KB (never fabricated grounding).

## Coverage honesty
Topics the official source site does not publish (e.g. standalone Fees/Placements pages, faculty bios)
are **not** advertised as prompts — the frontend surfaces only what the KB can ground today. This matches
the standing honesty mandate.

## Verdict
KB verified: single active version 4, 466 vectors on bge-m3, every visible prompt grounded with citations,
version integrity intact. **Zero unsupported prompts on the frontend.**
