# LMS UI — Report

**Date:** 2026-07-25. A new **"My Learning"** section on the existing design system.

## Page (`/my-learning`, authenticated)
Sections: **My Courses · Progress · Assignments · Announcements · Resources · Calendar**. Each renders real LMS data or a per-section "No learning data available."; when the whole account has no LMS, a single honest empty state explains that no LMS is connected yet. A **My Learning** link was added to the sidebar for all authenticated users (client-side `Link`).

## Admin
The Analytics dashboard gained an **LMS** panel: provider name + connected/not-connected pills, and an honest note that engagement metrics appear once an LMS is wired (no fabricated figures).

## Design
Existing tokens: glass cards (`bg-card/60 backdrop-blur`), progress bars, responsive grid, dark + light, loading / error / empty states.

## Verified (headless, real logins)
- **Student → My Learning:** heading + **"No learning data available."** empty state, **0 console errors, 0 warnings**.
- **Admin → Analytics → LMS panel:** shows `Provider: null` / `Not connected`, **0 errors**.
- `tsc` clean · ESLint 0 problems · `vitest` 15/15.
