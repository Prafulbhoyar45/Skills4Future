# Performance Report — Skills4Future Frontend v2

**Date:** 2026-07-22

## Techniques
| Technique | Where |
|-----------|-------|
| Memoized Markdown | `Markdown` is `React.memo` — streamed tokens re-render without re-parsing siblings |
| Local composer state | typing lives in `MessageComposer`; never re-renders the transcript |
| Stable callbacks | `handleSend`/`handleRegenerate`/`applyTurns` are `useCallback`; a `turnsRef` avoids stale-closure re-subscription |
| Selective store subscriptions | Zustand selectors (`chats`, `activeId`, single-chat lookups) — components re-render only on the slice they read |
| localStorage persistence | chat sessions persisted with a single debounced-by-action write; hydrate once on mount (no SSR mismatch) |
| Conditional mounts | citation detail / sources accordion render only when expanded (`AnimatePresence`) |
| CSS-driven motion | typing dots, glow, gradients are GPU-friendly CSS, not JS timers |
| Route remount isolation | `ChatView` keyed by `chatId` — switching chats mounts cleanly instead of imperatively clearing deep state |
| Lazy media | images `max-w-full`; no heavy syntax-highlight engine shipped (styled + copy-able code) |

## Bundle
- **No new runtime dependencies** in this sprint (reused `framer-motion`, `lucide-react`, `zustand`, `react-markdown`).
- Next.js App Router already code-splits per route; dialogs/menus are client components mounted on demand.

## Observed
- Incremental route compiles ~0.5–0.8s; `/`, `/login`, `/chat` serve 200.
- Streaming stays smooth (token deltas → memoized renderer; auto-scroll gated on content change); chat list operations are O(n) over a small local list.

## Follow-ups (non-blocking)
- `next/dynamic` for the Settings/About dialogs if first-paint budget tightens.
- Virtualize the transcript only if conversations reach hundreds of turns.
- Run `next build` for production Lighthouse numbers (dev mode is unoptimized by design).
