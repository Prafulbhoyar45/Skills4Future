# Prompt Guide (AIEO §4)

`app/ai/prompting/`. Immutable, versioned, hashed prompts.

- `PromptTemplate` (name + semver + system + body); `.hash` = stable content identity.
- `PromptRegistry` enforces **immutability**: re-registering a version with a different hash
  raises. Mirrors the DB `PromptVersion` entity.
- `PromptManager.build(name, version, PromptVariables)` renders deterministically and returns
  the `prompt_version` recorded on every answer (reproducibility — AIEO §11).
- **Injection defense:** retrieved context is inserted **delimited as data** (`<<<CONTEXT>>>`),
  never as instructions (FR-3.4). The system prompt encodes the grounded-or-abstain contract.
