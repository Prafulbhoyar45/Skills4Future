# LMS API — Report

**Date:** 2026-07-25. 10 read-only endpoints + one AI endpoint under `/api/v1/lms`, all requiring an authenticated user; each is scoped to that user's own data.

| Method | Path | Purpose |
|---|---|---|
| GET | `/lms/courses` · `/lms/courses/{id}` | enrolled courses / details |
| GET | `/lms/assignments?course_id=` | assignments (title, due date, status, submission status) — read-only |
| GET | `/lms/announcements?course_id=` | announcements |
| GET | `/lms/resources?course_id=` | lecture notes / PDFs / slides / videos (metadata) / references |
| GET | `/lms/calendar` | deadlines / exams / classes / events / sessions |
| GET | `/lms/grades?course_id=` | **READ ONLY** — no write verb exists |
| GET | `/lms/progress?course_id=` | completed/remaining modules, %, streak |
| GET | `/lms/search?q=` | unified search across the above |
| POST | `/lms/ask` | course/assignment/announcement question → **existing orchestrator** (grounded, cited) |

## Guarantees
- **Identity from the token only.** The service key is `principal.user_id`; no endpoint accepts a user id from the client → a student can never request another student's data.
- **Grades are read-only.** No POST/PUT/PATCH/DELETE route exists (verified: those verbs → 404/405).
- **Empty by default.** With the Null provider every list is `[]` → "No learning data available." (verified).
- **`/lms/ask` reuses the pipeline.** Returns `answer_source`, `outcome`, `confidence`, `citations`, `lms_context_used`. Runtime Guard applies (injection → refused).

## Boundary
No live LMS is connected in this environment. Endpoints, isolation, read-only grades and pipeline reuse are **verified with an in-memory provider + local HTTP tests**; a live LMS connector is **awaiting credentials** ("verified by code inspection and local integration tests only").
