# Error Guide (AICD §12)

All errors use the **canonical `ErrorEnvelope`** (unchanged since Phase 2.3): `code`, `message`,
`category`, `correlation_id`, `trace_id`, `retryable`, `details`. Mapping (framework handlers):

| Domain error | HTTP |
|---|---|
| ValidationError / RequestValidationError | 400 / 422 |
| AuthenticationError | 401 |
| AuthorizationError | 403 |
| BusinessError | 409 |
| RateLimitError | 429 (+ Retry-After) |
| ProviderError / DatabaseError / AIError | 502 / 503 |
| unhandled | 500 |

Internals/stack traces never cross the boundary; `correlation_id` links to server logs/audit.
**Abstention is not an error** — it is a 200 chat response.
