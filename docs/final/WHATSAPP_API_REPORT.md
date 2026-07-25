# WhatsApp API — Report

**Date:** 2026-07-25. Three endpoints (2 public webhook, 1 admin). Live send/receive awaits WhatsApp Business credentials; everything below the credential line is locally tested.

## Endpoints (`/api/v1/whatsapp`)
| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/webhook` | verify-token handshake | Meta subscription verification — echoes `hub.challenge` iff `hub.verify_token` matches |
| POST | `/webhook` | HMAC-SHA256 signature | inbound messages; verifies `X-Hub-Signature-256` over the raw body, parses, dispatches to the pipeline, returns `{status:ok, processed:N}` |
| GET | `/status` | **ADMINISTRATOR** | connection / webhook / phone-number status for the dashboard (secrets masked) |

## Message handling
- **Text / interactive** → orchestrator (KB) or `DocumentIntelligence` (if the user has uploaded a PDF) → grounded answer → formatted with a Sources list → sent.
- **Document (PDF/DOCX/TXT)** → downloaded via Cloud API → indexed into the session workspace → confirmation reply. *(download needs credentials)*
- **Image / audio / location / unknown** → polite "I can only handle text and PDF" reply. Never crashes.

## Configuration (env only)
`WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_VERIFY_TOKEN`, `WHATSAPP_APP_SECRET`, optional `WHATSAPP_API_BASE_URL`, `WHATSAPP_DEFAULT_ROLE`. The channel is inactive (`configured=false`) until all four secrets are present. **No secret is hardcoded.**

## Evidence
- `GET /webhook` with no configured token → **403**; bad-signature `POST /webhook` → **403** (executed).
- `GET /status`: trainer → **403**, admin → **200** (`not_configured` here — no credentials).
- Verify-token handshake + HMAC verification unit-tested (valid accept / tamper reject / unconfigured reject).
- Live outbound send + real webhook delivery: **verified by code inspection + local tests with a fake client** — awaiting live credentials.
