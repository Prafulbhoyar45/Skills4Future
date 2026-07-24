# Performance Report — Frontend Polish Sprint

**Date:** 2026-07-22

## Techniques applied
| Technique | Where |
|-----------|-------|
| **Memoized Markdown** | `Markdown` is `React.memo` — streamed answers re-render token-by-token without re-parsing sibling components. |
| **Stable callbacks** | `handleSend` / `handleRegenerate` wrapped in `useCallback`; message actions are local state so a keystroke in the composer never re-renders the transcript. |
| **Local composer state** | The textarea value lives inside `MessageComposer`; typing does not touch `ChatView` or the message list. |
| **Auto-resize without layout thrash** | `useLayoutEffect` measures once per value change; capped at 200px. |
| **List keys** | Every mapped list (turns, citations, example/follow-up prompts) uses stable keys — no index churn on updates. |
| **Remount isolation** | "New chat" swaps a route key so a fresh conversation mounts cleanly instead of imperatively clearing deep state. |
| **CSS-driven animation** | Typing dots, shimmer, fade utilities are pure CSS keyframes (GPU transforms), not JS timers. |
| **Conditional mounts** | Sources accordion / citation detail render only when expanded (`AnimatePresence`), keeping the initial answer paint light. |

## Bundle / dependency impact
- Added **`react-markdown` + `remark-gfm`** (the only new runtime deps) to render rich answers. These are tree-shakeable and client-only; the Markdown component is imported solely by the chat message.
- No heavy syntax-highlight engine was added (code blocks are styled + copy-able without shipping a highlighter), keeping the bundle lean.

## Runtime characteristics (observed)
- Dev route compiles: ~0.5–0.8s incremental; all routes serve 200.
- Streaming remains smooth — token deltas append to a memoized renderer; auto-scroll uses `scrollTo({behavior:"smooth"})` gated on content change.
- No layout shift during load: skeletons/typing indicator occupy stable space; the composer is fixed at the bottom of a flex column.

## Recommended follow-ups (not blocking)
- Consider `next/dynamic` lazy-loading of `Markdown` for the first paint of the empty state (marginal, since the welcome screen has no markdown).
- Virtualize the transcript if conversations grow to hundreds of turns (not needed for demo-length chats).
- Production build (`next build`) for real Lighthouse numbers — dev mode is unoptimized by design.
