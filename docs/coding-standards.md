# Coding Standards

Implements LLD §16 (coding standards) and §17 (engineering standards). Enforced by
tooling (Ruff, mypy, ESLint, Prettier) and CI.

## Naming (LLD §16)

| Item | Convention | Example |
|------|-----------|---------|
| Python modules/files | `snake_case.py` | `error_response.py` |
| Python classes | `PascalCase` | `ErrorEnvelope` |
| Python funcs/vars | `snake_case` | `get_settings` |
| TS components | `PascalCase` | `ChatWindow.tsx` |
| TS hooks/utils | `camelCase` | `useChatStream.ts` |
| Directories | `kebab-case` | `shared-contracts/` |
| Error classes | `*Error`, category-prefixed slug | `RetrievalError` / `retrieval.failure` |
| Domain terms | **carried verbatim** across tiers | `GroundingGate`, `LLMProvider`, `AnswerResult` |

> Domain names from the architecture (Grounding Gate, Hallucination Guard,
> Citation Generator, AIOrchestrator, Retriever, etc.) are **frozen vocabulary** —
> reuse them exactly; do not invent synonyms.

## Formatting

- Python: Ruff format (Black-compatible), 100-char lines, double quotes.
- TypeScript: Prettier, 100-char, double quotes, trailing commas.
- Line endings: LF (except Windows scripts — see `.gitattributes`).

## Structure (LLD §17)

- **SOLID**, **Clean/Hexagonal**, **Dependency Inversion**: business/AI/domain depend
  on **ports**, never on infrastructure.
- **No circular dependencies** (an `arch-check` fitness test is wired into CI in the
  Backend phase, LLD §8).
- **DRY/KISS/YAGNI**: shared contracts in `shared-contracts/`; no premature abstraction;
  optional capabilities behind feature flags (default OFF).

## Comments & docs

- Explain **why**, not what. Document invariants (esp. grounded-or-abstain) and
  non-obvious trade-offs.
- Every public interface/port documents its contract + failure behaviour.
- Record implementation-level decisions as [ADRs](adr/README.md).

## Logging (LLD §10)

- Structured JSON only; always include `correlation_id`.
- Use the correct channel (`application`, `ai`, `audit`, `security`, `performance`,
  `prompt`, `retrieval`, `evaluation`, `cost`).
- Never log PII/secrets — central redaction is on, but do not rely on it as a crutch.

## Errors (LLD §11 / AICD §12)

- Raise typed domain errors (`AppError` subclasses); never leak internals across the
  API boundary.
- **Abstention is not an error** — never model a "no grounded answer" as an exception.
