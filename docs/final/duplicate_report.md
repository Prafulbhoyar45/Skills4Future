# KB Duplicate Analysis (RC3 TASK 2)

**Date:** 2026-07-24 · All figures are execution output from this run. Targets that were not met are reported as not met.

Pairwise comparison of **all 35 documents** indexed in KB v1, using the platform's existing
`jaccard` shingle similarity (no new algorithm). Threshold = `DEFAULT_NEAR_DUPLICATE_THRESHOLD` = **0.90**.

## True semantic duplicates (>= 0.90): **1 pair**

| Similarity | Kind | Documents |
|:----------:|------|-----------|
| **0.972** | website ↔ website | `Shell-Edunet … Internship 5 …` ↔ `Shell-Edunet … Internship 5 …` |

## Cross-source (PDF ↔ website) — measured, and materially BELOW the duplicate threshold

| Similarity | PDF document | Closest website document |
|:----------:|--------------|--------------------------|
| 0.632 | Internship 3 | Internship — Overview, Eligibility & Benefits |
| 0.426 | Skills4Future Homepage Overview | Skills4Future Program \| Edunet Foundation |
| 0.325 | Internship 1 | Shell-Edunet … Internship |
| 0.312 | Skills4Future Capstone Project Stories | Capstone Project Stories |
| 0.277 | Skills4Future Impact Stories | Impact Stories |
| 0.232 | Faculty Development Program (Part 2) | Faculty Development Program |
| 0.110 | Skills4Future Program Partners | Internship — Overview |
| 0.065 | Student Development Program | FAQs |
| 0.012 | Internship 2 | Shell-Edunet … Internship |

### Honest correction to the RC1 audit
RC1 described these as "topical twins" driving the retrieval regression. **By the platform's own
similarity measure they are NOT duplicates** — every cross-source pair scores 0.012–0.632, far below
0.90. They are *topically overlapping but textually distinct* captures. Deleting them purely to move
a metric would have been metric-gaming and would have destroyed legitimate knowledge.

## Duplicate classes requested

| Class | Found |
|-------|-------|
| website vs pdf | **0** at >= 0.90 (max observed 0.632) |
| pdf vs pdf | **0** |
| near duplicates | **1** (website ↔ website, 0.972) |
| cross-domain duplicates | **0** |
