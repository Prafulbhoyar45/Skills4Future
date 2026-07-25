# WhatsApp Integration — Architecture (Phase 7)

**Date:** 2026-07-25 · **Additive only.** No change to Hybrid RAG, Runtime Guard, Citation Engine, Provider Failover, Voice, Analytics, Ask-PDF, or the existing chat APIs. The DB schema already had `ChannelType.whatsapp` — **no schema change**.

## Principle: one pipeline, many channels
WhatsApp is a **thin adapter**, not a second chatbot. Inbound text is answered by the **exact same** `build_orchestrator(...).answer(...)` the web app uses (Hybrid RAG → Runtime Guard → grounding → citations → provider failover). PDFs reuse the Ask-PDF engine (`DocumentIntelligence`). Persistence reuses `ChatRepository`.

```
WhatsApp ─┐
Web UI  ──┼─▶ (channel adapter) ─▶ Conversation mapping (channel=whatsapp) ─▶ ORCHESTRATOR
Future  ──┘                                                                    │ Hybrid RAG · Runtime Guard
                                                                               │ Grounding · Citations · Failover
                                                                               ▼
                                                        format for WhatsApp ◀── grounded AnswerResult
                                                               │
                                                        WhatsApp Cloud API (send)
```

## Components (all new, additive)
| Module | Role |
|---|---|
| `config.WhatsAppSettings` | env-only credentials (`WHATSAPP_ACCESS_TOKEN/PHONE_NUMBER_ID/VERIFY_TOKEN/APP_SECRET`), `configured` gate |
| `channels/whatsapp/signature.py` | GET verify-token handshake + POST HMAC-SHA256 signature verification |
| `channels/whatsapp/parser.py` | webhook payload → normalized `IncomingMessage` (text/interactive/document/image/location/unsupported); ignores statuses & garbage |
| `channels/whatsapp/formatter.py` | grounded answer → WhatsApp plain text; strips `[source N]`; appends readable **Sources** (document titles, never IDs) |
| `channels/whatsapp/client.py` | Cloud API `send_text` + `download_media`, bounded retry (429/5xx/timeout); refuses to send without credentials |
| `channels/whatsapp/service.py` | maps phone→user (idempotent WhatsApp user), loads/creates `channel=whatsapp` conversation, routes to orchestrator/Ask-PDF, persists, formats, sends |
| `api/v1/routers/whatsapp.py` | `GET/POST /whatsapp/webhook` (public, signature-verified) + `GET /whatsapp/status` (admin) |
| `business/analytics.py` (+) | channel distribution (conversations/messages by channel) |
| `features/analytics` (+) | dashboard **Channels** + **WhatsApp** panels |

## Multilingual, Ask-PDF, Analytics — reused
- **Multilingual:** the orchestrator's language pipeline is unchanged; WhatsApp answers in the detected language.
- **Ask-PDF:** a PDF sent via WhatsApp is downloaded and indexed into the same session-isolated `DocumentWorkspace`; subsequent questions route to `DocumentIntelligence`.
- **Analytics:** WhatsApp conversations/messages land in the same tables with `channel=whatsapp`; Phase-6 analytics counts them by channel (verified: web 380 / whatsapp 2).

## Credential boundary (honest)
Live send, media download, and real Meta webhooks require WhatsApp Business credentials that are **not present** in this environment. Those paths are implemented and **verified by code inspection + local tests with a fake outbound client**; end-to-end delivery is **awaiting live credentials**.
