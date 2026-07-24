# Streaming Validation Report — Grok

**Date:** 2026-07-22 · Endpoint: `POST /api/v1/chat/stream` (SSE) · Frontend: **unchanged**.

## How streaming works (unchanged by the migration)
The SSE adapter runs the grounding graph to a final `ChatOutcome`, then **segments the completed
answer into `token` events** and appends metadata/citations/confidence/cost/done. This design is
provider-agnostic — Grok's answer streams to the browser exactly as Gemini's did.

## Live verification (via Grok)
Query "What is Skills4Future?" → SSE event sequence:

| event | count |
|-------|-------|
| open | 1 |
| metadata | 1 |
| token | 23 |
| citations | 1 |
| confidence | 1 |
| cost | 1 |
| done | 1 |

- `cost` event payload: `{"tokens_in": 1615, "tokens_out": 22, "provider": "grok"}` — confirms Grok generated the response.
- `citations` event carries real `chunk_id`/`document_id`/`kb_version_id` (the field-name fix from the prior task holds).
- Identical event contract to the Gemini version → **no frontend change required** (the client's `useChatStream` reducer is untouched).

## Result
SSE streaming works exactly as with Gemini: incremental tokens, then citations + confidence + done.
Multilingual answers (Hindi/Gujarati) stream the same way (Unicode passes through the SSE `data:` JSON).
