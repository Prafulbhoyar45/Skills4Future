#!/usr/bin/env bash
# D-2 · Knowledge bootstrap — build a KB from COMMITTED SOURCE KNOWLEDGE ONLY.
#
# A clean clone contains no vectors, no PostgreSQL dump and no .knowledge-store (all
# deliberately uncommitted). This script reconstitutes a knowledge base by running the
# platform's EXISTING ingestion pipeline over `server/knowledge_sources`, which IS
# committed (10 PDFs + 64 metadata/docs files).
#
# Nothing here bypasses governance:
#   * ADR-015 — the published version records provider/model/dimension/metric/space_id
#   * ADR-016 — vectors land in the per-space column for the detected dimension
#   * Workload governance — runs on the `benchmark` credential profile, so a bulk
#     embed can never spend serving quota
#
# Idempotent: exits 0 without changes if an active KB version already exists.

set -euo pipefail

cd /app

echo "── Skills4Future knowledge bootstrap ─────────────────────────────"
echo "embedding provider : ${S4F_AI_EMBEDDING_PROVIDER:-ollama}/${S4F_AI_EMBEDDING_MODEL:-bge-m3}"
echo "source knowledge   : /app/knowledge_sources"

# Guard: never rebuild over an existing KB. Publishing is an immutable, governed action.
existing=$(python - <<'PY'
import asyncio, sys
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
from sqlalchemy import text
from app.infrastructure.persistence.engine import get_engine

async def main():
    try:
        async with get_engine().connect() as conn:
            n = (await conn.execute(text(
                "SELECT count(*) FROM kb_versions WHERE is_active"))).scalar()
            print(int(n or 0))
    except Exception:
        print(0)

asyncio.run(main())
PY
)

if [ "${existing}" != "0" ]; then
  echo "an active KB version already exists — bootstrap is a no-op (idempotent)"
  exit 0
fi

# Every stage must target the SAME connector store as the crawl. Without `--source pdf`
# the loader stages default to the website connector-id and look for a manifest the PDF
# crawl never wrote ("missing document_manifest.json at website_skills4future.in/...").
SRC="--source pdf"

echo "── 1/6 crawl (PDF connector, offline: no network required) ───────"
python -m app.ingestion.cli crawl $SRC --input knowledge_sources

echo "── 2/6 register ──────────────────────────────────────────────────"
python -m app.ingestion.cli register $SRC --input knowledge_sources

echo "── 3/6 approve ───────────────────────────────────────────────────"
python -m app.ingestion.cli approve $SRC --input knowledge_sources

echo "── 4/6 embed (self-hosted; no cloud embedding API) ───────────────"
python -m app.ingestion.cli embed $SRC --input knowledge_sources

echo "── 5/6 index ─────────────────────────────────────────────────────"
python -m app.ingestion.cli index $SRC --input knowledge_sources

echo "── 6/6 publish (immutable version, records its embedding space) ──"
python -m app.ingestion.cli publish $SRC --input knowledge_sources

echo "── verification ──────────────────────────────────────────────────"
python - <<'PY'
import asyncio, sys
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
from sqlalchemy import text
from app.infrastructure.persistence.engine import get_engine

async def main():
    async with get_engine().connect() as conn:
        row = (await conn.execute(text(
            "SELECT v.version_number, v.embedding_provider, v.embedding_model, "
            "       v.embedding_dimension, v.embedding_space_id, "
            "       (SELECT count(*) FROM chunks c WHERE c.kb_version_id = v.id), "
            "       (SELECT count(*) FROM embeddings e JOIN chunks c2 ON c2.id = e.chunk_id "
            "          WHERE c2.kb_version_id = v.id) "
            "FROM kb_versions v WHERE v.is_active"))).first()
    if row is None:
        raise SystemExit("BOOTSTRAP FAILED: no active KB version after publish")
    version, provider, model, dim, space, chunks, vectors = row
    print(f"  active version : v{version}")
    print(f"  embedding space: {provider}:{model}@{dim} [{space}]")
    print(f"  chunks         : {chunks}")
    print(f"  vectors        : {vectors}")
    if not chunks or vectors != chunks:
        raise SystemExit(f"BOOTSTRAP FAILED: {vectors} vectors for {chunks} chunks")
    print("  BOOTSTRAP OK")

asyncio.run(main())
PY
