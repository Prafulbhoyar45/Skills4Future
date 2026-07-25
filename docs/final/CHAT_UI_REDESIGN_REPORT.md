# Chat UI Redesign Report — 2026-07-25

Part 2 (Chat experience) + Part 4 (Prompt input). The chat surface was already strong; V2 upgrades the
**input** to a premium glass composer and documents the full, verified chat feature set.

## Prompt input (Part 4) — elevated

`features/chat/MessageComposer.tsx`:

| Aspect | Change |
|---|---|
| Surface | `border bg-card` → **`.s4f-glass`** (translucent, blurred, theme-aware) |
| Focus | ad-hoc `focus-within:shadow-md` → **`.s4f-focus-glow`** (soft brand ring + drop shadow) |
| Send button | added **`transition-transform hover:scale-105 active:scale-95`** micro-interaction |
| Preserved | auto-resizing textarea (`max-h-[200px]`), Enter-to-send / Shift+Enter newline, `sr-only` label, `aria-label`, grounding-reassurance helper line, Stop button while streaming |

Result: the composer now reads as a floating premium input (ChatGPT/Claude-class) while keeping every
existing interaction and accessibility affordance.

## Chat experience (Part 2) — verified feature inventory

`features/chat/ChatView.tsx` + `MessageBubble.tsx` (reviewed; already premium, preserved):

| Feature | Status |
|---|---|
| Rounded bubbles, comfortable spacing (`space-y-6`, `rounded-2xl`, `leading-7`) | ✅ present |
| Markdown rendering (`components/shared/Markdown`) — headings, lists, code, tables | ✅ present |
| Beautiful citations (`SourcesAccordion`, expandable, KB-only guarded) | ✅ present |
| Source badges — green "Knowledge Base" vs blue "General AI", tooltip-explained | ✅ present |
| Typing indicator (`TypingIndicator`) + streaming caret (`animate-pulse`) | ✅ present |
| Auto-scroll to newest content on stream/answer | ✅ present |
| Timestamps (`formatTime`, locale-aware) | ✅ present |
| Message actions: Copy, Read-aloud (TTS, lang-aware, pause/resume/stop), Regenerate, Feedback | ✅ present |
| Actions reachable on **touch** (prior-pass fix: visible `<sm`, hover-reveal `sm+`) | ✅ fixed |
| Error state with Retry, follow-up suggestions after last answer | ✅ present |
| `dir="auto"` on user bubbles for HI/GU script direction | ✅ present |

## Requested items intentionally **not** added (scope + honesty)

Part 2 lists Share / Export / Pinned messages / conversation dividers / attachment-in-chat. These are
**new product features**, and the brief's own "DO NOT" section says *"Do not invent new chatbot
features"* and *"Do not redesign workflows."* Adding Share/Export/Pinning would introduce new data flows
(persistence, share links, export formats) beyond a visual polish and beyond the current backend
contract. **They were deliberately not fabricated.** If desired, they can be scoped as a proper feature
with backend support — called out here rather than stubbed as non-functional UI.

Attachment/drag-drop upload already exists as a first-class surface — the **Document Workspace**
(Ask-PDF) — with animated drag-drop; see `CHAT_UI_REDESIGN_REPORT`'s companion notes and the Document
Workspace section of `UX_IMPROVEMENTS_REPORT.md`.

## KB fidelity
The follow-up suggestion chips remain the 5 live-verified `FOLLOWUP_PROMPTS`. No prompt was added.

## Files
`features/chat/MessageComposer.tsx`, `styles/globals.css` (glass/focus-glow). `ChatView`/`MessageBubble`
reviewed and preserved.
