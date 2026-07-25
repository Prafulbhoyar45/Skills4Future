# Environment Configuration Guide — v1.0.0

All config is 12-Factor via `S4F_`-prefixed env vars. `.env` is git-ignored; `.env.example` has placeholders + local dev defaults only.

## Core
| Var | Purpose |
|---|---|
| `S4F_ENVIRONMENT` | development / testing / staging / production |
| `S4F_SERVER_CORS_ALLOW_ORIGINS`, `S4F_SERVER_TRUSTED_HOSTS` | web security |
| `S4F_SECURITY_JWT_SECRET` (**secret, vault**) | JWT signing |
| `S4F_DB_*` (`S4F_DB_PASSWORD` **secret, vault**) | Postgres |
| `S4F_DATABASE_EMBEDDING_DIMENSION=1024` | bge-m3 space |

## AI / providers
| Var | Purpose |
|---|---|
| `S4F_AI_LLM_PROVIDER=grok`, `S4F_AI_CHAT_MODEL` | generation |
| `S4F_AI_GENERATION_CHAIN` | `provider:model,…` failover chain |
| `S4F_AI_CIRCUIT_BREAKER_THRESHOLD/_COOLDOWN_SECONDS` | breaker tuning |
| `S4F_AI_EMBEDDING_PROVIDER=ollama`, `S4F_AI_EMBEDDING_MODEL=bge-m3` | embeddings |
| `GROK_API_KEY` / `GOOGLE_API_KEY` / `S4F_AI_OPENAI_API_KEY` (**secrets, vault**) | provider keys |
| `S4F_AI_DOCUMENT_MAX_UPLOAD_MB`, `S4F_AI_DOCUMENT_WORKSPACE_TTL_SECONDS` | Ask-PDF |

## Channels / integrations
| Var | Purpose |
|---|---|
| `WHATSAPP_ACCESS_TOKEN / PHONE_NUMBER_ID / VERIFY_TOKEN / APP_SECRET` (**secrets, vault**) | WhatsApp (channel inactive until all set) |
| `S4F_LMS_PROVIDER=null` | LMS connector (`null` default → no fabricated data) |

## Rules
- Never commit real secrets; production secrets come from the vault/CI only.
- Non-production profiles read their own key vars (evaluation/benchmark), isolated from production.
