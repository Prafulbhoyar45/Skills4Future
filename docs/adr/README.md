# Architecture Decision Records (ADRs)

ADRs capture **implementation-level** decisions made while building the frozen
architecture. They do **not** override the approved architecture documents — those
are the source of truth. When an implementation decision would change a frozen
architecture decision, raise an **ACR** (ARB §18) instead.

## Process

1. Copy [`0000-template.md`](0000-template.md) to `NNNN-short-title.md` (next number).
2. Fill in context, decision, alternatives, consequences.
3. Open a PR; ADRs touching architecture areas require `@architecture-board` review
   (see CODEOWNERS).
4. Status flows: `Proposed → Accepted → (Superseded | Deprecated)`.

## Index

| # | Title | Status |
|---|-------|--------|
| [0001](0001-repository-and-tooling-baseline.md) | Repository & tooling baseline (Phase 2.1) | Accepted |
