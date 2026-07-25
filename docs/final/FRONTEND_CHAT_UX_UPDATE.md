# Frontend Chat UX Update

**Date:** 2026-07-25 · Changes to distinguish answer sources and clean the homepage.

## Source badges

Every assistant answer now shows a source badge above its metadata row
(`features/chat/MessageBubble.tsx`, `SourceBadge`):

| Badge | Meaning | Icon | Colour |
|-------|---------|------|--------|
| 🟢 **Knowledge Base** | Grounded RAG answer; carries citations | Database | emerald |
| 🔵 **General AI** | Model's general knowledge; NO citations | Sparkles | sky |

Each badge has a tooltip explaining the distinction. Abstentions show no badge (they are handled by
the existing confidence/abstention indicator).

## Citations are structurally KB-only

The message renderer now guards `turn.answerSource !== "general_ai"` before rendering the sources
accordion. Even if a `general_ai` turn somehow arrived with citations, the UI would not display
them — a second, independent enforcement of "only RAG responses may contain citations", on top of
the backend guarantee that general answers are constructed with an empty citation list.

## Data flow

`answer_source` is threaded end-to-end with no new request shape:

* Non-streaming: `ChatResponse.answer_source` (`types/api.ts`).
* Streaming: added to the SSE `metadata` event; consumed in `useChatStream` (`answerSource` state,
  default `knowledge_base`); carried into the assistant `ChatTurn` in `ChatView`.

## Homepage suggestion cards — audited and cleaned

Every card's prompt was run through the **live full pipeline** (not guessed). Result:

| Card | Verdict |
|------|---------|
| Program Overview | ✅ KB |
| Course Details & Curriculum | ✅ KB |
| AI for Sustainable Development | ✅ KB |
| ~~EV Technology Fundamentals~~ | ❌ **abstained (no_context) — removed** |
| Admission & Enrollment | ✅ KB |
| Certifications & Assessments | ✅ KB |
| Learning Management System | ✅ KB |
| ~~Training Schedule~~ | ❌ **abstained (no_context) — removed** |
| Frequently Asked Questions | ✅ KB |
| Student & Trainer Support | ✅ KB |

The two removed cards immediately triggered the general-AI fallback (the KB has no EV-technology or
class-schedule content), which the task forbids for suggestion cards. Replacements:

* **Internships & Projects** — a KB-valid card ("What internships and projects are available?"),
  verified to answer from the KB with citations.
* **Ask me anything** — a general-purpose card (`general: true`, empty prompt). Clicking it focuses
  the composer so the user types their own question, answered via Hybrid Chat Mode. This is the
  ChatGPT-like entry point.

The post-answer follow-up chips were also cleaned: "When are classes conducted?" (a KB miss) was
replaced with "What internships are available?" (KB-valid).

## Verification

* `tsc --noEmit` — clean.
* `next build` — compiled successfully, 11/11 static pages.
* ESLint — 0 errors on changed files (one pre-existing unrelated warning).

## Not changed

No routing, API contract shape, auth, or layout redesign. The badge and card changes are additive
and localized to the chat feature.
