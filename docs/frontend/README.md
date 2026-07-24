# Frontend Guide (Phase 2.7)

The enterprise frontend (`client/`) — Next.js App Router + TypeScript (strict) + Tailwind +
shadcn/ui + React Query + React Hook Form + Zod + Framer Motion. It is **purely a presentation
layer**: it renders what the API returns and never contains AI or business logic.

## Structure (`client/`)
| Folder | Purpose |
|--------|---------|
| `app/` | App Router routes, layouts, error/loading/status pages |
| `components/ui/` | shadcn/ui design-system primitives |
| `components/layout/` | App shell (header/sidebar/footer/boundaries/ProtectedRoute) |
| `components/shared/` | Cross-feature widgets (ThemeToggle) |
| `features/{chat,knowledge,admin,auth}/` | Feature UIs (chat is the centerpiece) |
| `hooks/` | React Query + interaction hooks (useChatStream, useConversations, …) |
| `services/` | API client + SSE client + typed endpoint wrappers |
| `store/` | Zustand client state (auth, ui) + token storage abstraction |
| `providers/` | Query/Theme/Toast/Auth providers + composition |
| `types/` | API contract types (mirror AICD; replace with generated `@contracts/*`) |
| `lib/` | `cn`, env, formatters, route/query-key constants |
| `styles/` | Tailwind + design tokens (light/dark) |

## Critical rule
The frontend NEVER builds prompts, generates citations, computes confidence, retrieves, or
accesses pgvector. **Everything AI-related comes from the backend.**

## Run
```bash
cd client && npm ci && npm run dev   # http://localhost:3000
npm run check                        # lint + format + typecheck + test
```
Set `NEXT_PUBLIC_API_BASE_URL` to the backend (default `http://localhost:8000/api/v1`).

## Guides
[Components](component-guide.md) · [State](state-guide.md) · [API Integration](api-integration-guide.md) ·
[Streaming](streaming-guide.md) · [Accessibility](accessibility-guide.md) · [Deployment](deployment-guide.md)
