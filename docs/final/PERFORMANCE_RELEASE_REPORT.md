# Performance Release Report — 2026-07-25

Executed performance/quality gates (Part 11).

## Build & static analysis
| Gate | Result |
|---|---|
| TypeScript `tsc --noEmit` | ✅ clean |
| ESLint | ✅ 0 problems |
| Vitest | ✅ 15/15 |
| Playwright | ✅ 18/18 |
| Backend pytest | ✅ 306 passed, 14 skipped (73.88% coverage) |
| `next build` | ✅ 13 routes, static prerender |

## Bundle
| Metric | Value |
|---|---|
| Shared First Load JS | **103 kB** |
| `/chat` | 274 kB First Load |
| `/` (landing) | 188 kB |
| `/analytics` | 219 kB |
| `/my-learning` | 217 kB |

No new dependency across the V1–V4 refinement + this audit; shared bundle stable at 103 kB.

## Runtime latency (observed during executed tests)
- Chat grounded answers returned within the 120s client budget; typical multilingual e2e 4–12s (dominated
  by generation, not retrieval). Retrieval + pgvector search is sub-second.
- Ask-PDF upload+index of a small doc: `ready` immediately (1 chunk).
- Playwright full suite: 18 tests in ~21s against the live stack.
- Backend suite: 306 tests in ~39s.

## Cold start / memory
- Containers healthy and stable (`server`, `db`, `cache`, `ollama` all `healthy`) after 8h uptime — no
  crash/restart observed.
- Ollama embedding model persists in a volume (pulled once); server waits on `ollama` health before
  starting (embedding readiness gated).

## Known capacity constraint (not a code perf issue)
Groq **free-tier generation quota** rate-limits under sustained/burst load → `provider_unavailable`
abstentions. This is throughput/availability, addressed by a paid tier or local generation — not a
rendering, bundle, or backend-latency problem. Retrieval, grounding, and the frontend are unaffected.

## Regressions
None. All gates that were green before this audit remain green; the audit's only code edits (demo seed,
compose restart policy, one stale e2e assertion) do not affect runtime performance.

## Verdict
Performance verified: gates green, bundle lean and stable, containers healthy, no regressions. The single
capacity item is the external generation quota.
