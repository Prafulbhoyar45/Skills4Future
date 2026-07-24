# Knowledge Gap Analysis — Root Causes

**Date:** 2026-07-24 · Knowledge-engineering sprint. Read-only with respect to code: no architecture, LangGraph, retrieval, embedding, vector-store, prompt, frontend, backend, API or chunking change was made. Every figure is execution output.

Per the brief, **exactly one** root cause is assigned per gap, and retrieval is never blamed without
proof. **In this audit, retrieval was blamed zero times** — every gap traces to the knowledge layer
or to the official source.

## Root-cause distribution

| Root cause | Topics affected | Fixable by us? |
|------------|-----------------|:--------------:|
| **Question outside scope** (source never published it) | policies · events · resources · placement · mentors · certification (partly) | ❌ No |
| **Missing document** (published but not ingested) | registration | ✅ **Yes — now** |
| **Missing section** (topic thin in an existing document) | eligibility · certification · capstone · impact | ✅ Yes |
| **Knowledge fragmentation** (facts split across chunks) | program_overview · internship_general · expert | ✅ Yes |
| **Duplicate source** (removal destroyed attribution) | internship_5 | ✅ **Yes — regression** |
| Poor metadata | — none identified | — |
| Outdated source | — none identified | — |
| Ambiguous wording | — none identified | — |

## 🔴 GAP-01 — Internship 5 weekly detail was DELETED from the active KB (regression)

**Evidence:**
```
v1 (archived): Internship 5 — Projects & Cycle            2 chunks
               Internship 5 — Weekly Milestones & Details 14 chunks
v3 (ACTIVE):   Internship 5 — Projects & Cycle            2 chunks     <-- 14-chunk doc GONE
```
Cohorts 1, 2, 3, 4 and 6 each retain both documents; **only cohort 5 lost its detail document.**

**Root cause: duplicate source.** The RC3 de-duplication removed a document scored 0.972 similar to
another cohort's weekly plan. That similarity is real — weekly milestones are near-identical across
cohorts — but the removal destroyed **cohort-5 attribution**. A question about Internship 5's weekly
submissions can no longer be answered from cohort-5 content.

**Fix:** restore the Internship 5 weekly document into a new KB version. **Effort: hours. Priority: P1.**
*(This is a defect introduced by an earlier cycle of this programme and is reported as such.)*

## 🟠 GAP-02 — `/register` is published but never ingested

**Evidence:** `/register` → **HTTP 200, 293 words**; KB query for registration-form content →
**0 chunks**. Registration coverage sits at **40%** with 9 of 15 questions only partially answerable.

**Root cause: missing document.** **Fix: ingest `/register` via the existing website connector.
Effort: hours. Priority: P1.**

## 🟠 GAP-03 — Administrative topics are not published by the source

`/privacy-policy`, `/terms`, `/code-of-conduct`, `/events`, `/announcements`, `/resources`,
`/downloads`, `/brochure`, `/placement`, `/careers`, `/mentors`, `/certification` — **all 404.**

**Root cause: question outside scope.** The chatbot *correctly* abstains on these. **No ingestion
work can fix them** — they require the programme to publish the content. Escalate to the content
owner; do not attempt to synthesise answers.

## 🟡 GAP-04 — Four navigation links are broken on the official site

`/student-registration`, `/course-content`, `/curriculum`, `/program` are advertised in the site menu
and all return **404**. Users following those links get nothing, and the chatbot cannot cover
curriculum questions in the depth the menu implies. **This is a website defect to report to the
owner**, and it explains why `courses` sits at 80% rather than higher.

## 🟡 GAP-05 — Concepts absent from the entire corpus
Terms that appear in no chunk and block multiple questions: `dates` (6), `options` (6), `sdp` (5 —
the acronym itself is never spelled out), `policy` (4), `evaluated` (2), `submissions` (2),
`difference` (2), plus eligibility specifics (`diploma`, `branches`, `commitment`).

**Root cause: missing section.** These are short additions to documents that already exist — an
eligibility matrix, an assessment/evaluation section, and spelling out "SDP" alongside "Student
Development Program" so the acronym is searchable.
