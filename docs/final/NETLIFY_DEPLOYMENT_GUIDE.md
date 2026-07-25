# Netlify Deployment Guide — Skills4Future Frontend — 2026-07-25

Based on inspected repository files and an executed local build. No application code changed — the only
addition is `netlify.toml` (deployment configuration).

## What is being deployed
The Next.js 15 client in `client/`. The **FastAPI backend is NOT deployed on Netlify** (Netlify hosts the
frontend only). The browser calls the backend directly at `NEXT_PUBLIC_API_BASE_URL`.

## Inspected facts (evidence)
| Question | Finding |
|---|---|
| Next.js version | **15.5.21** — supported by the Netlify Next runtime |
| React | 19.0.0 (supported by Next 15) |
| Output mode | none set → standard `.next` server build; `next build` reports all 14 routes `○ (Static)` prerendered |
| Netlify Next runtime required? | **Yes** — `@netlify/plugin-nextjs` (preserves `next.config.mjs` `headers()` + `/manifest.webmanifest`) |
| netlify.toml required? | It did not exist → **created** at repo root |
| Middleware | **None** (no `middleware.ts`) → no edge limitations |
| Server actions / route handlers / node APIs | **None** in app source (only the `manifest.ts` metadata route) |
| next/image remote domains | **None** used → no `remotePatterns` needed |
| Package manager / lockfile | npm (`package-lock.json`, `packageManager: npm@10.8.2`) |
| Node | `engines: >=20 <21`, root `.nvmrc=20` → **Node 20** |
| Env vars in code | Only `NEXT_PUBLIC_API_BASE_URL` and `NEXT_PUBLIC_ENVIRONMENT` |
| Local build | `npm install` + `npm run build` → **success** (14 routes, 103 kB shared, `.next/BUILD_ID` produced) |

## Required environment variables (set in Netlify UI before the build)
`NEXT_PUBLIC_*` values are inlined at **build time**, so they must exist before Netlify builds.

| Variable | Required | Value |
|---|---|---|
| `NEXT_PUBLIC_API_BASE_URL` | **Yes** | The public HTTPS URL of the FastAPI backend, ending in `/api/v1` — e.g. `https://api.yourdomain.com/api/v1`. (Do not invent — provide the real backend host.) |
| `NEXT_PUBLIC_ENVIRONMENT` | Optional | `production` (defaults to `development`) |

The default fallback is `http://localhost:8000/api/v1`, which is non-functional in production — the app
will build but every API call fails until `NEXT_PUBLIC_API_BASE_URL` is set to a reachable backend.

## Backend prerequisites (outside Netlify)
1. The FastAPI backend (server/), Postgres+pgvector, and Ollama must be hosted on a platform that runs
   containers/Python (Netlify cannot). Point `NEXT_PUBLIC_API_BASE_URL` at it.
2. **CORS:** add the Netlify site origin (e.g. `https://<site>.netlify.app` and any custom domain) to the
   backend's `S4F_SECURITY_CORS_ALLOW_ORIGINS`, or the browser will block API calls.

Endpoints the frontend calls (base + `/api/v1`): `/auth/login`, `/chat`, `/chat/stream`, `/conversations`,
`/document-workspace/*`, `/analytics/*`, `/lms/*`, `/whatsapp/status`, `/health`.

## netlify.toml (created, repo root)
```toml
[build]
  base = "client"
  command = "npm run build"
  publish = ".next"
[build.environment]
  NODE_VERSION = "20"
[[plugins]]
  package = "@netlify/plugin-nextjs"
```

## Netlify UI settings (equivalent to the toml)
- Base directory: `client`
- Build command: `npm run build`
- Publish directory: `.next` (relative to base → `client/.next`)
- Functions directory: leave default (the Next runtime manages its own functions — do not customize)
- Node version: `20` (via `NODE_VERSION`)

## Deploy steps
1. Push the repo (now including `netlify.toml`) to GitHub.
2. In Netlify: New site from Git → select the repo. The base/build/publish come from `netlify.toml`.
3. Add env vars `NEXT_PUBLIC_API_BASE_URL` (and `NEXT_PUBLIC_ENVIRONMENT=production`).
4. Deploy. Netlify auto-installs `@netlify/plugin-nextjs` and builds `client/`.
5. Add the Netlify origin to the backend CORS allow-list.
