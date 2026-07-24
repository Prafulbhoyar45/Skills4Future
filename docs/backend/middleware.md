# Middleware Guide (AICD §3, SIDA §6)

| Middleware | Responsibility |
|------------|----------------|
| `TrustedHostMiddleware` | Host allow-list (`security.trusted_hosts`) |
| `CORSMiddleware` | Origin allow-list, credentials, exposes correlation headers |
| `GZipMiddleware` | Response compression (`server.gzip_min_size_bytes`) |
| `SecurityHeadersMiddleware` | `X-Content-Type-Options`, `X-Frame-Options`, Referrer-Policy, COOP; HSTS opt-in |
| `BodySizeLimitMiddleware` | Rejects oversized bodies (413) — DoS guard (SIDA §6) |
| `RequestLoggingMiddleware` | Structured access log + latency metric; slow-request warning |
| `CorrelationIdMiddleware` | Binds `X-Correlation-Id`/`X-Trace-Id`/`request_id`; echoes headers |

## Correlation & context (AICD §3, LLD §10)
- Client may supply `X-Correlation-Id`; otherwise one is generated (UUID).
- Bound into logging `ContextVar`s so every log line carries it; reset after the request
  so ids never leak across requests.
- **Not authentication** — no identity is established (auth is a later phase).

## No auth middleware
Per phase constraints, there is **no authentication middleware** in Phase 2.3.
