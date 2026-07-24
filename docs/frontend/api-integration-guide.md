# API Integration Guide

- **`services/apiClient.ts`** — single REST funnel: base URL, Bearer auth interceptor,
  `X-Correlation-Id` propagation (AICD §3), bounded retry for idempotent GETs, and error
  normalization to `ApiError` (canonical `ErrorEnvelope`). 401 → session-expiry handler.
- **Typed contracts** live in `types/api.ts` (mirror the AICD DTOs). Replace with generated types
  from `shared-contracts/` once the OpenAPI source of truth is authored — no duplication.
- **Endpoint wrappers**: `chatService`, `knowledgeService`, `adminService`, `authService` — thin,
  typed, no logic.
- **Auth**: the client posts credentials to `/auth/login` (backend issuance) or accepts a dev token;
  it never validates/issues tokens itself.
