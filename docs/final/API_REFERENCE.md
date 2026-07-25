# API Reference — v1.0.0 (base `/api/v1`)

Auth: Bearer JWT (`POST /auth/login` → `access_token`). Errors use a canonical envelope. Abstention is a 200 (grounded-or-abstain).

## Auth & health
| Method | Path | Notes |
|---|---|---|
| POST | `/auth/login` | `{email,password}` → `{access_token}` |
| GET | `/health` · `/health/live` · `/health/ready` | probes (public) |

## Chat (existing pipeline)
| POST | `/chat` | `{content,language,conversation_id,client_message_id}` → grounded answer + citations + `answer_source` |
| POST | `/chat/stream` | SSE stream |
| POST | `/chat/feedback` | rating |
| GET | `/conversations…` | history |

## Ask-PDF (`/document-workspace`, auth)
| POST | `/upload` (multipart) · GET `` (list) · DELETE `/{id}` · POST `/chat` · POST `/summarize` | session-isolated; grounded doc answers + citations; combined KB mode |

## Analytics (admin)
| GET | `/analytics/dashboard?range=today|7d|30d|all` | real metrics + honest empties |
| GET | `/analytics/health` | live system health |

## WhatsApp channel
| GET | `/whatsapp/webhook` | verify-token handshake |
| POST | `/whatsapp/webhook` | HMAC-signed inbound → same pipeline |
| GET | `/whatsapp/status` (admin) | connection/webhook/phone status |

## LMS (auth, per-user)
| GET | `/lms/courses` `/courses/{id}` `/assignments` `/announcements` `/resources` `/calendar` `/grades` (read-only) `/progress` `/search` | scoped to the caller |
| POST | `/lms/ask` | course/assignment question → same orchestrator |

## Admin / knowledge
| GET | `/admin/*` (admin) | provider status, config |
| … | `/documents/*`, `/knowledge/*` | governed KB document + version management |
