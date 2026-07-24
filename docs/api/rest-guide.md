# REST Guide (AICD §4)

- **Versioning:** all endpoints under `/api/v1` (registry extension point — Phase 2.3).
- **DTOs:** strict Pydantic v2 (`extra="forbid"`), typed, field-validated. Responses use typed
  models; errors use the canonical `ErrorEnvelope`.
- **Thin controllers:** routers call use-cases / services and map results. Chat → `ChatUseCase`
  → `AIOrchestrator`; Knowledge → Phase 2.4 services; Admin → read-only config/metrics.
- **Abstention = 200:** a grounded-or-abstain outcome is a successful response with
  `outcome: "abstained"` and empty citations — never an error.
- **Pagination:** cursor/limit via the shared `pagination_params` dependency.
- **OperationIds** are stable (e.g. `chatSendMessage`) and drive SDK generation (AICD §15).
