# Integration Guide (Phase 2.6)

## Run
```bash
make setup && docker compose up -d db
cd server && alembic upgrade head            # + autogenerate baseline (Phase 2.2 docs)
uvicorn app.main:app --reload                # http://localhost:8000/docs
```

## Auth for calls
Mint a dev token (helper): `sign_access_token(subject=..., roles=[RoleType.STUDENT])` and send
`Authorization: Bearer <token>`. Production issuance is a later phase.

## Tests
- DB-free (CI): auth/authz/OpenAPI/streaming/error-mapping (`pytest tests/api -m unit`).
- DB-backed: persistence + knowledge (`S4F_RUN_DB_TESTS=true pytest tests/api tests/knowledge -m db`).
- Full chat E2E requires a populated vector store + a real embedder whose dimension matches
  `S4F_DB_EMBEDDING_DIMENSION` (OI-8) — exercised via the AI eval harness (AC-11), not unit tests.

## Notes
- Rate limiting is app-level (in-process); enable via `S4F_SECURITY_RATE_LIMIT_ENABLED=true`.
  Distributed (Redis) limiting is the production seam (SIDA §12).
