# Running State & Operator Guide

Snapshot of the live local platform and how to operate/restart it.

## Live endpoints (verified)
| Service | URL | State |
|---------|-----|-------|
| Frontend | http://localhost:3001 | up (Next.js dev) |
| API | http://localhost:8000 | up, DB healthy |
| Swagger | http://localhost:8000/docs | up |
| Postgres+pgvector | localhost:5432 | healthy (KB v1 active) |
| Redis | localhost:6379 | healthy |

## Log in from the frontend
Full email/password login is deferred in the codebase (see Known Issues #2); the LoginForm provides a
**developer-token** path. To sign in:
1. Mint a token (server venv):
   ```bash
   cd server && source .env   # or export the S4F_* vars
   .venv/Scripts/python.exe - <<'PY'
   import uuid
   from app.api.v1.security.jwt import sign_access_token
   from app.infrastructure.persistence.enums import RoleType
   email="student@skills4future.local"
   uid=uuid.uuid5(uuid.NAMESPACE_DNS, f"skills4future-user:{email}")
   print(sign_access_token(subject=email, roles=[RoleType.STUDENT], user_id=uid))
   PY
   ```
   (Use `RoleType.ADMINISTRATOR`/`TRAINER` for the other seeded users.)
2. Open http://localhost:3001 → **Sign in** → paste the token in **"Developer token"** → **Use token** → routed to `/chat`.
3. Ask: *"What is Skills4Future?"* → grounded answer + citations + confidence via Gemini.

Seeded users: `admin@ / trainer@ / student@skills4future.local` (default dev password in `init_seed.py` — rotate before sharing). JWTs expire in 1h.

## Restart the stack
```bash
# datastores
docker compose up -d db cache

# API (Windows-safe launcher; env from server/.env or /tmp export)
cd server && source .env   # exports S4F_* + GOOGLE_API_KEY
nohup .venv/Scripts/python.exe run_local.py > /tmp/s4f_server.log 2>&1 &

# frontend
cd client && nohup npm run dev > /tmp/s4f_client.log 2>&1 &
```

## Re-run / refresh knowledge (existing pipeline)
```bash
cd server && source .env; OUT=../.ingestion-store
# Windows: use the selector-loop wrapper
.venv/Scripts/python.exe scripts/run_cli.py register --output "$OUT"
.venv/Scripts/python.exe scripts/run_cli.py approve  --output "$OUT"
.venv/Scripts/python.exe scripts/run_cli.py embed    --output "$OUT"   # Gemini embeddings
.venv/Scripts/python.exe scripts/run_cli.py verify   --output "$OUT"
.venv/Scripts/python.exe scripts/run_cli.py publish  --output "$OUT"
```
Run `register` exactly once per publish cycle (each run mints a new KB version; the stage checkpoint
coordinates approve/embed/verify/publish). Re-seed anytime: `python scripts/init_seed.py` (idempotent).

## Configuration
All config loads through `app/config/settings.py`. Secrets live only in git-ignored `server/.env`
(`GOOGLE_API_KEY`). Provider is swappable via `LLM_PROVIDER`/`EMBEDDING_PROVIDER` (Gemini active).
