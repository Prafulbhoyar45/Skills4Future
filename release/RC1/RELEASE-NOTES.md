# Release Notes — RC1

**Product:** Skills4Future AI Chat Agent · **Release:** RC1 · **Architecture:** frozen v1.0 (ARB)
**Server:** skills4future-server v0.1.0 (Python 3.12) · **Client:** skills4future-client v0.1.0 (Node 20)

## Summary
First release candidate of an enterprise, multilingual, RAG assistant that answers **only** from an
approved knowledge base — **grounded-or-abstain, citation-required, no hallucination**. All nine
implementation phases (2.1–2.9) are complete and internally verified.

## Included
- Backend (FastAPI) with thin API, auth (JWT/API key), RBAC, SSE streaming, knowledge management,
  admin, interaction persistence with immutable audit.
- AI runtime (LangGraph) with provider abstraction (Gemini/Claude/OpenAI/Ollama), retrieval with
  metadata-pre-filter-before-ANN, guardrails (grounding gate, hallucination guard), citations,
  confidence, immutable prompt/KB versions.
- Frontend (Next.js) — chat with live streaming, citations, confidence, abstention UX, knowledge &
  admin surfaces; zero client-side AI logic.
- Evaluation framework + golden dataset + release gates; full CI (`release-gate.yml`).

## Verified (offline, executed)
architecture fitness (no cycles, thin API, import resolution, invariants) · python compile ·
scorer tests (4/4) · eval-gate blocks non-performing systems · zero blocker TODO/FIXME ·
frontend AI-free · no committed secrets. See `FINAL-VALIDATION-REPORT.json`.

## Known limitations (governance/data — not code)
Numeric AI thresholds (OI-3), embedding model (OI-8), supported languages (OI-1), IdP/SSO (OI-6),
minors/privacy policy (blocker), provider DPAs, SLAs/RPO-RTO are **pending governance closure**.
Golden dataset is a seed set. Token issuance (login) endpoint deferred to a user-management phase.
Networked build/test (npm ci / pip install / docker) runs in CI, not offline.

## Upgrade / rollback
Clean install (first RC). Rollback: see `docs/release/ROLLBACK-CHECKLIST.md`.
