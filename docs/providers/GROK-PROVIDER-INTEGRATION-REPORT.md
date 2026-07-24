# Grok Provider Integration Report

**Date:** 2026-07-22 · Provider: `grok` (xAI-compatible) via the existing provider abstraction. No second abstraction created.

## Credential reality check (verified against the live APIs — not assumed)
The supplied key `gsk_…` is a **Groq Cloud** key, **not** an xAI key:
- `GET https://api.x.ai/v1/models` → **400** "Incorrect API key provided."
- `GET https://api.groq.com/openai/v1/models` → **200** (15 models). `grok-4` is **not** served by Groq (it's an xAI model).

Because both xAI and Groq expose the **same OpenAI-compatible Chat Completions API**, the adapter was
built once and pointed — via config — at the endpoint the key authenticates to (Groq), with a valid
served model. To use genuine xAI `grok-4`, supply an `xai-` key and set
`GROK_BASE_URL=https://api.x.ai/v1`, `S4F_AI_CHAT_MODEL=grok-4` — **no code change.**

## Implementation (existing abstraction reused)
| Piece | Change |
|-------|--------|
| `ProviderType` enum | added `GROK = "grok"` (Python) + `ALTER TYPE provider_type ADD VALUE 'grok'` (DB enum) |
| `AISettings` | added `grok_api_key` (aliases `XAI_API_KEY`/`S4F_AI_GROK_API_KEY`/`GROK_API_KEY`) and `grok_base_url` (default `https://api.x.ai/v1`) |
| `adapters.py` | new `GrokLLMAdapter` implementing the **existing `LLMProvider` port** (`generate`/`health`/`capabilities`); registered in `_LLM_ADAPTERS` + `build_llm_adapter` |
| config | `S4F_AI_LLM_PROVIDER=grok`; **embeddings unchanged** (`gemini`) |

## Capabilities supported (verified live)
| Capability | Result |
|-----------|--------|
| Chat completion | ✅ `generate → "OK"`, provider=grok, token usage returned |
| Streaming | ✅ Groq SSE deltas confirmed; app SSE segments the answer (see Streaming report) |
| Temperature | ✅ passed through (`GenerationParams.temperature`) |
| Max tokens | ✅ `max_tokens` set from `max_output_tokens` |
| System prompt | ✅ sent as `role:system` (the existing grounding prompt, unchanged) |
| Retry | ✅ exponential backoff on 429/5xx/network (`ai.max_retries`) |
| Timeout | ✅ `httpx` client timeout (`ai.request_timeout_seconds`) |
| Structured errors | ✅ non-retryable HTTP → `RuntimeError` with status+body; router falls back |

No new SDK added — the adapter uses `httpx` (already a dependency). `arch_check` PASSED.
