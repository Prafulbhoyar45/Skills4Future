"""Build KB v4 under Embedding Space Contract v2 (self-hosted bge-m3 via Ollama).

Governed migration — uses the platform's existing mechanisms, adds none:

  * KB versioning        -> v4 is a NEW immutable version; v3 is never mutated
  * Embedding Space IDs  -> v4 records its own space, computed by the same process as v1
  * Per-space storage    -> v4 vectors land in `vector_1024`; v3's stay in `vector`
  * Provider abstraction -> embeddings come from the OllamaEmbeddingAdapter, not raw HTTP
  * Workload governance  -> mass embedding is refused on production credentials

Content is COPIED VERBATIM from v3: identical text, ordinals, document links and metadata.
Only the embeddings are regenerated, which is what makes any measured difference
attributable to the embedder alone. A SHA-256 over the copied content is compared against
v3 to prove the copy is exact.

Run:  python -m scripts.kb_v4_build_contract_v2 [--dry-run]
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import sys
import time

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from sqlalchemy import text

from app.ai.embeddings.space import (
    DistanceMetric,
    EmbeddingSpace,
    Normalization,
    vector_column_for,
)
from app.ai.embeddings.workload_governance import (
    BulkWorkload,
    require_non_production_credentials,
)
from app.ai.providers.adapters import build_embedding_adapter
from app.config import get_settings
from app.infrastructure.persistence.engine import get_engine
from app.infrastructure.persistence.enums import ProviderType

TARGET_VERSION = 4
BATCH = 16


def content_checksum(rows) -> str:
    """Order-independent digest over (ordinal, content) so the copy can be proven exact."""
    digest = hashlib.sha256()
    for ordinal, content in sorted(rows):
        digest.update(f"{ordinal}\x00{content}\x00".encode())
    return digest.hexdigest()


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="validate without writing")
    args = parser.parse_args()

    require_non_production_credentials(BulkWorkload.MASS_EMBEDDING)

    ai = get_settings().ai
    model = ai.embedding_model
    adapter = build_embedding_adapter(ProviderType.OLLAMA)

    # ---- 1. Detect the dimension from the model itself (never hardcoded) -------------
    detected = await adapter.detect_dimension(model)
    space = EmbeddingSpace(
        provider="ollama",
        model=model,
        dimension=detected,
        metric=DistanceMetric.COSINE,
        normalization=Normalization.L2,
    )
    column = vector_column_for(detected)
    print(f"Contract v2 space : {space.describe()}")
    print(f"detected dimension: {detected} (from the model, not configuration)")
    print(f"storage column    : embeddings.{column}")

    engine = get_engine()
    async with engine.connect() as conn:
        source = (
            await conn.execute(
                text(
                    "SELECT v.id::text, v.version_number, "
                    "  (SELECT count(*) FROM chunks c WHERE c.kb_version_id = v.id) "
                    "FROM kb_versions v WHERE v.is_active"
                )
            )
        ).first()
        if source is None:
            raise SystemExit("no active KB version to copy from")
        src_id, src_version, src_chunks = source[0], int(source[1]), int(source[2])

        src_rows = (
            await conn.execute(
                text("SELECT ordinal, content FROM chunks WHERE kb_version_id = :v"), {"v": src_id}
            )
        ).all()
        src_checksum = content_checksum([(int(r[0]), r[1]) for r in src_rows])

        existing = (
            await conn.execute(
                text("SELECT id::text FROM kb_versions WHERE version_number = :n"),
                {"n": TARGET_VERSION},
            )
        ).first()

    print(f"source            : v{src_version} ({src_chunks} chunks) checksum={src_checksum[:16]}…")
    if existing:
        raise SystemExit(
            f"KB v{TARGET_VERSION} already exists ({existing[0]}) — refusing to rebuild"
        )
    if args.dry_run:
        print("\nDRY RUN — no writes performed")
        return

    # ---- 2. Create v4 (INACTIVE) with its recorded space ------------------------------
    async with engine.begin() as conn:
        new_id = (
            await conn.execute(
                text(
                    """
            INSERT INTO kb_versions (
                version_number, is_active, notes,
                embedding_provider, embedding_model, embedding_dimension,
                distance_metric, normalization, embedding_schema_version,
                embedding_space_id, embedding_created_at)
            VALUES (:n, false, :notes, :p, :m, :d, :metric, :norm, :sv, :sid, now())
            RETURNING id::text
            """
                ),
                {
                    "n": TARGET_VERSION,
                    "notes": f"Embedding Space Contract v2 — self-hosted {model} via Ollama "
                    f"(migrated from v{src_version})",
                    "p": space.provider,
                    "m": space.model,
                    "d": space.dimension,
                    "metric": space.metric.value,
                    "norm": space.normalization.value,
                    "sv": space.schema_version,
                    "sid": space.space_id,
                },
            )
        ).scalar()

        # ---- 3. Copy chunks + metadata VERBATIM ---------------------------------------
        await conn.execute(
            text(
                "INSERT INTO chunks (id, document_id, kb_version_id, ordinal, content, tenant_id) "
                "SELECT gen_random_uuid(), document_id, :new, ordinal, content, tenant_id "
                "FROM chunks WHERE kb_version_id = :old"
            ),
            {"new": new_id, "old": src_id},
        )

        # Metadata is matched on (document_id, ordinal) — the natural key of a chunk within
        # a version — so role scopes, language and lifecycle dates carry over untouched.
        await conn.execute(
            text(
                """
            INSERT INTO chunk_metadata (chunk_id, role_scopes, language, effective_date,
                                        expiry_date, topic, tags, extra)
            SELECT nc.id, m.role_scopes, m.language, m.effective_date,
                   m.expiry_date, m.topic, m.tags, m.extra
            FROM chunks nc
            JOIN chunks oc ON oc.kb_version_id = :old
                          AND oc.document_id = nc.document_id
                          AND oc.ordinal = nc.ordinal
            JOIN chunk_metadata m ON m.chunk_id = oc.id
            WHERE nc.kb_version_id = :new
            """
            ),
            {"new": new_id, "old": src_id},
        )

    # ---- 4. Verify the copy is byte-identical before embedding ------------------------
    async with engine.connect() as conn:
        new_rows = (
            await conn.execute(
                text("SELECT ordinal, content FROM chunks WHERE kb_version_id = :v"), {"v": new_id}
            )
        ).all()
        new_meta = (
            await conn.execute(
                text(
                    "SELECT count(*) FROM chunk_metadata m JOIN chunks c ON c.id = m.chunk_id "
                    "WHERE c.kb_version_id = :v"
                ),
                {"v": new_id},
            )
        ).scalar()
    new_checksum = content_checksum([(int(r[0]), r[1]) for r in new_rows])
    print(f"v{TARGET_VERSION} chunks copied  : {len(new_rows)} checksum={new_checksum[:16]}…")
    if new_checksum != src_checksum:
        raise SystemExit("CONTENT CHECKSUM MISMATCH — aborting before embedding")
    print(f"v{TARGET_VERSION} metadata rows  : {new_meta}")
    print("content checksum  : MATCHES source (copy is exact)")

    # ---- 5. Embed every chunk with the self-hosted model ------------------------------
    async with engine.connect() as conn:
        todo = (
            await conn.execute(
                text(
                    "SELECT id::text, content FROM chunks WHERE kb_version_id = :v ORDER BY ordinal, id"
                ),
                {"v": new_id},
            )
        ).all()

    label = space.model_version_label
    started = time.perf_counter()
    written = 0
    async with engine.begin() as conn:
        for i in range(0, len(todo), BATCH):
            batch = todo[i : i + BATCH]
            vectors = await adapter.embed([r[1] for r in batch], model=model)
            for (chunk_id, _content), vector in zip(batch, vectors, strict=True):
                if len(vector) != detected:
                    raise SystemExit(f"dimension drift: {len(vector)} != {detected}")
                # `column` is NOT user input — vector_column_for() only ever returns a value
                # from the fixed VECTOR_COLUMNS registry and raises for anything else. A
                # column name cannot be bound as a parameter, so interpolation is the only
                # option; the vector and label remain bound parameters.
                insert_sql = (
                    f"INSERT INTO embeddings (chunk_id, {column}, embed_model_version) "  # noqa: S608
                    f"VALUES (:cid, :vec, :label)"
                )
                await conn.execute(
                    text(insert_sql),
                    {"cid": chunk_id, "vec": str(vector), "label": label},
                )
                written += 1
            print(f"  embedded {min(i + BATCH, len(todo))}/{len(todo)}", end="\r")
    elapsed = time.perf_counter() - started
    print(
        f"\nembedded          : {written} chunks in {elapsed:.1f}s "
        f"({elapsed / max(written, 1) * 1000:.0f} ms/chunk)"
    )

    # ---- 6. Final verification --------------------------------------------------------
    async with engine.connect() as conn:
        report = (
            await conn.execute(
                text(
                    f"""
            SELECT count(*) FILTER (WHERE e.{column} IS NOT NULL),
                   count(*) FILTER (WHERE e.vector IS NOT NULL),
                   count(DISTINCT e.embed_model_version),
                   min(vector_dims(e.{column})), max(vector_dims(e.{column}))
            FROM embeddings e JOIN chunks c ON c.id = e.chunk_id
            WHERE c.kb_version_id = :v
            """
                ),
                {"v": new_id},
            )
        ).first()
        v3_intact = (
            await conn.execute(
                text(
                    "SELECT count(*) FROM embeddings e JOIN chunks c ON c.id = e.chunk_id "
                    "WHERE c.kb_version_id = :v AND e.vector IS NOT NULL"
                ),
                {"v": src_id},
            )
        ).scalar()

    print(f"v4 vectors in {column}: {report[0]}  (v1-space rows on v4: {report[1]})")
    print(f"v4 model versions : {report[2]}  dims min/max: {report[3]}/{report[4]}")
    print(f"v{src_version} untouched      : {v3_intact} vectors still present")
    print(f"\nKB v{TARGET_VERSION} built INACTIVE. Activate with the governed procedure.")


if __name__ == "__main__":
    asyncio.run(main())
