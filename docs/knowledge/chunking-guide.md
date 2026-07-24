# Chunking Guide (EDD §5)

`app/knowledge/chunking/`. The chunking **framework** — splits normalized text into
ordered `ChunkDraft`s. **No embeddings** are generated in this phase (EDD §5).

## Contracts
- `ChunkStrategy` (ABC): `chunk(text, config, metadata) → list[ChunkDraft]`.
- `ChunkDraft`: `ordinal`, `content`, `metadata` (`ChunkMetadataSpec` — the retrieval
  filter surface: role scope, language, effective/expiry).
- `ChunkingConfig`: `chunk_size`, `overlap`, `respect_blocks`.
- `ChunkValidator`: contiguous ordinals from 0, non-empty, size bounds.
- `ChunkStrategyRegistry`: select strategy by name.

## Strategies
| Name | Status |
|------|--------|
| `fixed` (`FixedSizeChunkStrategy`) | working — char window + overlap, deterministic |
| `semantic` | placeholder → `NotImplementedError` (needs embedding model, AI phase) |
| `recursive` | placeholder → `NotImplementedError` (finalized in AI phase) |

Defaults come from `S4F_KB_DEFAULT_CHUNK_SIZE` / `S4F_KB_DEFAULT_CHUNK_OVERLAP`. Final
chunking parameters are tuned in the AI phase once the embedding model (OI-8) is chosen.
