# Chat Experience Review — 2026-07-25

Part 2. A review of the chat surface against the requested polish list. The chat was refined across
V1–V3; this pass verifies each item and confirms no functionality changed.

## Item-by-item

| Item | State | Detail |
|---|---|---|
| Assistant avatar | ✅ | `BrandMark` (gradient tile + Sparkles), `size-32`, aligned to first text line (`mt-0.5`) |
| User avatar | ✅ | `Avatar` with "You" fallback, `size-8`, secondary tint |
| Thinking state | ✅ | `TypingIndicator` (staged `s4f-typing` dots) before first token |
| Streaming cursor | ✅ | Pulsing caret (`animate-pulse`, `w-[3px]`) appended while streaming |
| Citation chips / source cards | ✅ | `SourcesAccordion` (expandable, KB-only guarded); green "Knowledge Base" vs blue "General AI" badge |
| Markdown spacing | ✅ | `p mb-3 last:mb-0`, headings `mt-4/5 first:mt-0`, lists `space-y-1.5` — even rhythm |
| Code blocks | ✅ | Bordered `bg-muted/60`, `overflow-x-auto`, **Copy button reachable on touch** (V3 fix) |
| Tables | ✅ | Wrapped in `overflow-x-auto rounded-lg border`, header `bg-muted/60`, cell padding `px-3 py-2` |
| Numbered lists | ✅ | `list-decimal ml-5 space-y-1.5 marker:text-muted-foreground` |
| Block quotes | ✅ | `border-l-2 border-primary/40 pl-4 italic text-muted-foreground` |
| Keyboard navigation | ✅ | Real buttons/textarea; Enter send / Shift+Enter newline; focus-visible rings; actions reachable by keyboard + touch |
| Selection colour | ✅ | Brand-tinted `::selection` (V3) |

## Message actions (verified)
Copy · Read-aloud (TTS, language-aware, pause/resume/stop) · Regenerate (last turn) · Feedback. All
`aria-label`led, `size-7` ghost buttons, visible on touch and on hover/focus. Source badge shown only on
non-abstained answers; citations only on KB answers.

## Perceived performance in chat
- **Optimistic UI already present:** the user's message renders immediately on send (before the network
  round-trip), then the thinking state, then the streamed answer. No change needed.
- Auto-scroll follows new content smoothly; error state offers Retry.

## Functionality
**Unchanged.** This review made no code change to the chat — every item above was already implemented and
was verified, not modified. (The touch-reachability and selection-colour improvements landed in V3.)

## Verdict
The chat experience meets the premium bar (ChatGPT/Claude-class rendering, states, and actions) and is
release-ready. No fixes required in V4.
