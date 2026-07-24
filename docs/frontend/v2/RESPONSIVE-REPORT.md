# Responsive Report — Skills4Future Frontend v2

**Date:** 2026-07-22 · Breakpoints: `sm` 640 · `md` 768 · `lg` 1024 · `xl` 1280.

## Behavior by surface
| Surface | Mobile (<768) | Tablet (768–1024) | Desktop (≥1024) |
|---------|---------------|-------------------|-----------------|
| Landing | single column; hero `text-4xl`; features stack | features 2-up | `text-6xl`; features 3-up; brand glow |
| Login | single-column form; brand lockup above | same | two-panel (brand gradient + form) |
| Welcome cards | 1 column | 2 columns | **3 columns** (10 capability cards) |
| Chat transcript | full-width centered `max-w-3xl` | same | same, sidebar alongside |
| Composer | full-width rounded, auto-resize | centered `max-w-3xl` | centered `max-w-3xl` |
| Sidebar (chats/search/mgmt) | hidden (chat is full-bleed) | visible (`md:flex`, 288px) | visible |
| Header status pills | hidden (space) | KB/Gemini pills at `lg` | full pills + brand |

## Fluidity
- Content capped at `max-w-3xl` and centered for readable line length on ultrawide.
- Message bubbles cap at `max-w-[85%]`; markdown tables/code scroll inside `overflow-x-auto` (page never scrolls sideways).
- `text-balance`/`text-pretty` on hero; `dir="auto"` + word-break on long tokens/URLs.
- Dialogs (rename/delete/settings) are responsive Radix modals; undo snackbar is fixed bottom-center on all sizes.

## Known limitation (disclosed)
- The chat-management **sidebar hides below `md`** (phone shows the full-screen chat, the correct primary mobile experience). New Chat / Recent / Search / Rename / Delete are reachable on tablet + desktop. **Next step:** promote the sidebar to a slide-over drawer toggled by the header menu on mobile (state already exists via `useUiStore.sidebarOpen`; add `fixed inset-y-0` overlay + focus-trap). Contained, low-risk.

## Verified
- `/`, `/login`, `/chat` compile + serve 200; transcript has no horizontal overflow (wide content scrolls locally).
