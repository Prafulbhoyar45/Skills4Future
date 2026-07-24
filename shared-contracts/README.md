# shared-contracts/

**Purpose (LLD §2 / AICD §1):** single source of truth for API/DTO types shared by
client and server. Generated from the OpenAPI 3.1 contract so client and server
**cannot drift** (AICD §15, §16).

## Structure (populated in later phases)

```
shared-contracts/
├── openapi/        # OpenAPI 3.1 source of truth (authored before implementation)
├── generated/      # Auto-generated TS + Python types (do not hand-edit)
└── events/         # Internal event schemas (AICD §10) with schema_version
```

## Phase usage

- **Phase 2.1 (now):** placeholder only. No contracts authored yet.
- **Next (Contracts/Backend):** author `openapi/` and generate `generated/`.
- **Client & Server:** import types from here; never redefine DTOs locally.

> Files under `generated/` are marked `linguist-generated` in `.gitattributes`
> and must never be edited by hand.
