# Schema Guide — Entities & Relationships (EDD §3–§7)

All 33 EDD entities are modeled. Grouped by domain.

## Identity & Security (EDD §8)
- **User** ← UserRole → **Role** ← RolePermission → **Permission** (data-driven RBAC).
- **AuthCredential** (1:1 User, hashes only), **Session** (1:N), **RefreshToken**,
  **ApiKey** (hashed, scoped). **Tenant** (reserved, nullable on shardable entities).

## Knowledge & Vector (EDD §5–§6)
- **Document** 1:N **DocumentVersion** N:1 **KnowledgeBaseVersion** (immutable, monotonic).
- **Document** 1:N **Chunk** 1:1 **Embedding** (pgvector + HNSW) and 1:1 **ChunkMetadata**
  (role/language/date filter surface → retrieval RBAC).

## Chat (EDD §7)
- **ChatSession** 1:N **Message** (ordered by `sequence`), 1:1 **ConversationMemory**.
- Assistant **Message** → **Citation** (N, provenance to Chunk + KB version),
  1:1 **RetrievalLog**, 0..1 **Feedback**, 0..1 **Escalation**; carries `kb_version_id`,
  `prompt_version_id`, `outcome`, `confidence`.

## Provenance chain (the grounded-or-abstain invariant, persisted)
```
Message ──1:N──▶ Citation ──N:1──▶ Chunk ──N:1──▶ KnowledgeBaseVersion
        ──1:1──▶ RetrievalLog (filters, candidates, grounding decision)
        ──ref──▶ PromptVersion, kb_version_id, outcome, confidence
AuditLog (immutable snapshot) captures the same, hash-chained.
```

## Governance, Analytics, Audit
- **PromptVersion** (immutable, semver). **AuditLog** (append-only, hash-chained).
- **ProviderUsage** (tokens/cost). **EvaluationResult** (metrics + version tuple).
- **SystemConfiguration** (versioned), **FeatureFlag** (default OFF).
- **AnalyticsRollup** (idempotent upsert key), **ContentGap**, **Notification**,
  **LanguageMetadata**.

## Delete behavior (EDD §13)
- Soft delete (`deleted_at`) on user-facing aggregates (User, ChatSession, Message,
  Document). Hard delete reserved for DSR/retention.
- FK `ondelete`: `CASCADE` for owned children (messages, citations), `RESTRICT` for
  provenance-critical refs (citation→chunk/kb_version), `SET NULL` for optional links.
- Audit/RetrievalLog store **self-contained snapshots** so provenance survives deletes.

## Lazy-loading strategy
- `selectin` for small, frequently-needed collections (roles, credential, chunk_metadata).
- `joined` for 1:1 owner links used together.
- `noload` for large/rare collections (messages, chunks) — loaded explicitly by query
  in later phases to avoid N+1 and over-fetching.
