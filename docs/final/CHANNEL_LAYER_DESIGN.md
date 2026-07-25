# Channel Layer — Design

**Date:** 2026-07-25. A reusable seam so any channel (WhatsApp today; email/SMS later) reaches the single AI pipeline without duplicating it.

## Contract
A channel adapter is responsible for **transport + normalization only**:
1. Verify authenticity (WhatsApp: verify-token + HMAC signature).
2. Parse provider payload → a normalized inbound message (text / interactive / document / unsupported).
3. Resolve identity → a stable `user_id` + a channel-tagged conversation.
4. Call the **shared** pipeline (`orchestrator.answer` for KB; `DocumentIntelligence.answer` for Ask-PDF).
5. Persist via `ChatRepository` with the channel set.
6. Format the grounded result for the channel's surface and send.

It must **never** implement retrieval, grounding, guarding, or generation.

## Extensibility
- `ChannelType` enum already includes `web / whatsapp / email / voice`.
- `create_conversation(..., channel=ChannelType.WEB)` — one additive, backward-compatible param carries the channel; web callers are unchanged.
- Analytics groups by `chat_sessions.channel`, so a new channel appears automatically once it persists conversations.
- Identity: channels derive a deterministic `user_id = uuid5(ns, "<channel>:<external-id>")` and upsert a lightweight channel user (WhatsApp: `whatsapp-<phone>@channel.local`).

## Why the orchestrator, not the web ChatUseCase
The web `ChatUseCase` is HTTP/principal-shaped. The channel service instead calls the orchestrator (the pipeline itself) + `ChatRepository` (persistence) directly — the same underlying components — so there is **zero duplicated AI logic** and the web request path is untouched.

## Failure isolation
The webhook always returns 200 after accepting a signed payload; per-message handling is wrapped so a channel error is logged and contained (never crashes the webhook, never double-processes — Meta won't retry an accepted payload).
