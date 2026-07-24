# client/ — Frontend (Next.js + TypeScript + Tailwind + shadcn/ui)

Independent deployment unit (HLD; deploys to Vercel — SIDA §8). Strict presentation
tier: **holds no business truth and enforces no security boundary** (HLD §4). All
authorization is re-checked server-side.

## Layout (LLD §2.2)

| Path | Purpose | Phase |
|------|---------|-------|
| `app/(auth)` `(chat)` `(admin)` `(analytics)` | Route groups | Frontend |
| `components/ui` | shadcn/ui primitives | Frontend |
| `components/{chat,admin,analytics,shared}` | Feature components | Frontend |
| `hooks/` | `useChatStream`, `useAuth`, `useLanguage` | Frontend |
| `context/` | Auth/Language/Session providers | Frontend |
| `services/` | Typed API client, auth, SSE client | Frontend |
| `state/` | Lightweight client stores | Frontend |
| `types/` | Imported from `shared-contracts/` | Frontend |
| `styles/` | Tailwind base ✅ Phase 2.1 | — |

## What Phase 2.1 delivers here

- Toolchain: TypeScript (strict), ESLint (flat), Prettier, Vitest, Tailwind/PostCSS.
- A **minimal buildable shell** (`app/layout.tsx`, `app/page.tsx`) — a placeholder,
  **not product UI** — so the dev environment starts and CI builds green.
- `.env.example` (public, non-secret config only).

No chat, admin, analytics, or auth pages yet — by design.

## Commands

```bash
npm install        # or: make client-setup
npm run dev        # start dev server
npm run check      # lint + format:check + typecheck + test
```

## Standards (LLD §16)

`PascalCase` components, `camelCase` hooks/utils, strict TS, Prettier-enforced
formatting, path aliases `@/*` and `@contracts/*`. Types come from
`shared-contracts/` — never redefine DTOs locally (AICD §1).
