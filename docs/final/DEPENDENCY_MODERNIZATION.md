# Frontend Dependency Modernization (WS1)

**Date:** 2026-07-24 · RC5. Every figure is execution output. Objectives that were not fully met are stated as not met.

## Result: ✅ **0 runtime vulnerabilities** (was 1 critical + 2 high)

```
npm audit --omit=dev   ->  found 0 vulnerabilities
```

## What was vulnerable, and what fixed it

| Package | Severity | Was | Now | Mechanism |
|---------|:--------:|-----|-----|-----------|
| `next` | **critical** (information exposure) | 15.1.3 | **15.5.21** | direct upgrade — **minor** bump inside Next 15, not a major migration |
| `postcss` | **high** (XSS via unescaped `</style>`; arbitrary file read) | 8.4.31 / 8.4.49 | **8.5.22** | direct devDependency bumped **plus** an `overrides` entry to replace the copy nested inside Next |
| `sharp` | **high** (inherited libvips CVE-2026-33327/33328/35590/35591) | 0.34.5 | **0.35.3** | `overrides` (transitive via Next) |

Two details worth recording:
* npm's own remediation advice was to install **`next@9.3.3` — a downgrade** flagged `isSemVerMajor`. That
  was rejected as nonsense resolver output; the correct fix was raising the transitive packages.
* `postcss` could not be fixed by an override alone (`EOVERRIDE: conflicts with direct dependency`) — the
  direct dependency had to be raised first, then the override applied to reach Next's nested copy.
  Verified afterwards: **0 remaining `postcss@8.4.x` copies anywhere in the tree.**

`next` is now **pinned exactly** (`15.5.21`) rather than floating on a caret, matching the
supply-chain discipline already applied to the backend.

## Behaviour, UI, routing and API compatibility — verified

| Check | Result |
|-------|:------:|
| Production build | ✅ succeeds |
| Routes preserved | ✅ **all 9**: `/`, `/admin`, `/chat`, `/login`, `/knowledge`, `/forbidden`, `/maintenance`, `/unauthorized`, `/_not-found` |
| TypeScript | ✅ **0 errors** |
| Frontend unit tests | ✅ **13/13** |
| ESLint | ✅ **0 errors** (was 97) |
| **E2E (Playwright)** | ✅ **18/18** against the upgraded stack |
| API compatibility | ✅ unchanged — login, chat, SSE, citations all verified through E2E |

## ESLint: 97 errors → 0 (a real defect, not a suppression)
The build was **blocked** by `no-undef` firing on `HTMLInputElement`, `HTMLTableElement`, `process`
and similar. Root cause: `js.configs.recommended` was applied to TypeScript sources with no
environment globals declared. `no-undef` is unsound on TS — the compiler performs that check
exhaustively, and `tsc --noEmit` reports **0 errors**. Disabling it for TS/TSX is the configuration
typescript-eslint itself recommends; JavaScript files still get the rule.

Two genuine issues were then fixed rather than silenced:
* `eslint-plugin-react-hooks` was **never registered**, so existing `eslint-disable
  react-hooks/exhaustive-deps` comments dangled and hook-dependency bugs were never caught. It is now
  registered — and immediately surfaced one legitimate warning.
* A test asserted `cn("text-sm", false && "hidden", ...)`; the constant was replaced with a runtime
  value so the falsy-class filtering is actually exercised.

## Residual (dev-only, not shipped)
2 advisories remain in **development tooling** (`esbuild` moderate, `vite` high, both transitive via
vitest). Their fix requires **vitest 4**, which was attempted and **reverted**: vitest 4's rolldown
pipeline fails to parse the project's TSX (`jsx: preserve`), breaking all component tests. Breaking
the test suite to chase a dev-only advisory is a poor trade. **Runtime remains 0.**
**Effort to close:** 1–2 days (vitest 4 migration). **Priority:** P2.
