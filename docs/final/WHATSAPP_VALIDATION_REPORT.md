# WhatsApp — Validation Report

**Date:** 2026-07-25. Clear split between **executed** local tests and what **awaits live WhatsApp Business credentials**.

## Executed (local, no credentials) — `tests/channels/test_whatsapp.py`, 12/12 pass
| Area | Check | Result |
|---|---|---|
| Webhook verify | valid/invalid/unconfigured challenge | ✅ |
| Signature | valid HMAC accept; tamper/no-prefix/unconfigured reject | ✅ |
| Parser | text, interactive (button/list), document, image, location, unsupported; statuses & garbage ignored | ✅ |
| Formatter | strips `[source N]`; readable Sources (titles, deduped); abstention has no sources | ✅ |
| HTTP webhook | no-config GET → 403; bad-signature POST → 403 | ✅ |
| Admin status | trainer → 403; admin → 200 (`not_configured`) | ✅ |
| **Same pipeline** | WhatsApp text → orchestrator → grounded KB answer + Sources; persisted `channel=whatsapp` | ✅ |
| **Runtime Guard** | injection via WhatsApp → refused, no leak, no citations | ✅ |
| Analytics | channel distribution shows real `whatsapp` counts (web 380 / whatsapp 2; msgs 416 / 4) | ✅ |
| Admin dashboard | Channels + WhatsApp panels render; 0 console errors/warnings | ✅ (headless) |

## Awaiting live WhatsApp Business credentials — "verified by code inspection + local integration tests only"
- Real Meta-signed webhook delivery.
- Outbound `send_text` to the Cloud API (exercised via a fake client locally; live send needs a token/phone-number-id).
- Media (PDF) **download** for Ask-PDF over WhatsApp (ingestion tested with in-memory bytes; live download needs credentials).
- Interactive buttons/quick-replies rendered on a real device.

## Not marked complete beyond evidence
Per the phase rules, no live send or webhook is claimed as end-to-end delivered. The channel is **implemented, locally verified, and inactive until credentials are provided** (`configured=false`).
