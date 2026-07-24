# Deployment Guide

- **Target:** Vercel (independent client deploy — SIDA §8). Static + SSR; edge/CDN cached assets.
- **Build:** `npm ci && npm run build` (Next.js). `npm run check` gates lint/format/type/test in CI.
- **Config:** public env only (`NEXT_PUBLIC_*`) — the client holds NO secrets (HLD §4). Set
  `NEXT_PUBLIC_API_BASE_URL` to the backend API. CORS allow-list is configured server-side (AICD §13).
- **Security headers:** baseline in `next.config.mjs`; full CSP/WAF at the edge (SIDA §6).
- **Independent of the server:** client and server deploy separately against the versioned API
  contract; type drift is prevented by generating types into `shared-contracts/` (future).
