# Responsive Design Report — Frontend Polish Sprint

**Date:** 2026-07-22 · Breakpoints: Tailwind `sm` 640 · `md` 768 · `lg` 1024 · `xl` 1280.

## Behavior by surface
| Surface | Mobile (<768) | Tablet (768–1024) | Desktop (≥1024) |
|---------|---------------|-------------------|-----------------|
| **Landing** | single column, hero scales `text-4xl`; feature cards stack | hero grows; 3 cards in a row | `text-6xl` headline, full 3-up grid |
| **Login** | single column form; brand lockup shown inline above the form | same | two-panel: gradient brand panel + form |
| **Chat transcript** | full-width, centered `max-w-3xl` column with comfortable padding | same, more breathing room | same; sidebar visible alongside |
| **Composer** | full width, rounded, auto-resize; hints wrap | centered `max-w-3xl` | centered `max-w-3xl` |
| **Example / follow-up cards** | 1 column | 2 columns (`sm:grid-cols-2`) | 2 columns |
| **Sidebar** | hidden (header shows brand); chat is full-bleed | visible (`md:flex`) | visible |
| **Header** | menu + mobile brand + account | brand hidden (sidebar owns it) | same |

## Fluidity techniques
- Content column capped at `max-w-3xl` and centered so line length stays readable on ultrawide displays.
- Message bubbles cap at `max-w-[85%]`; markdown tables/code scroll inside their own `overflow-x-auto` containers so long content never breaks the page width.
- `text-balance` / `text-pretty` on hero copy for clean wrapping.
- Word-breaking on long tokens/URLs in answers (`[word-break:break-word]`).

## Known limitation (documented, not hidden)
- **Mobile sidebar** currently hides below `md` (the chat takes the full screen, which is the right primary mobile experience). "New chat" and "Recent chats" are reachable on tablet/desktop; on phones they are not yet surfaced. **Recommended next step:** promote the sidebar to a slide-over drawer toggled by the existing header menu button on mobile (state already exists via `useUiStore.sidebarOpen`; add a `fixed inset-y-0` overlay + backdrop + focus trap). This is a contained, low-risk addition.

## Verified
- `/`, `/login`, `/chat` render and compile at all widths; no horizontal page overflow on the transcript (wide content scrolls locally).
