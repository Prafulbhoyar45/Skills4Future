# LMS Integration — Report

**Date:** 2026-07-25.

## What integrates, and how it reuses everything
- **Courses / Assignments / Announcements / Resources / Calendar / Grades / Progress** — normalized read-only projections fetched via the provider, scoped to the signed-in user.
- **AI over LMS** ("Explain Module 3", "Summarize this week's lecture", "Help me understand Assignment 2") → `/lms/ask` grounds the question with the relevant LMS text (when present) and routes it through the **one existing orchestrator**. No second AI workflow.
- **Ask-PDF reuse** — LMS PDF/notes resources can be handed to the existing Document Intelligence engine (same session workspace) rather than a new document path.
- **Announcements / course questions** reuse the existing chat pipeline verbatim.
- **Analytics reuse** — an LMS section (provider status + engagement) was added to the Phase-6 dashboard; nothing duplicated.

## Provider model
`LMSProvider` is the single seam. Shipping default = `NullLMSProvider` (empty → honest). A real connector (Moodle/Canvas/Google Classroom) implements the same interface and is selected by `S4F_LMS_PROVIDER` — additive, no caller changes. `InMemoryLMSProvider` proved the plumbing + isolation in tests.

## Status
Implemented and locally verified. **No live LMS connected** → the default is empty everywhere. Live integration is **awaiting an LMS connector + credentials**; documented as "verified by code inspection and local integration tests only."
