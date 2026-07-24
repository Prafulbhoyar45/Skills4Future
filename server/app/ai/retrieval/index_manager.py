"""Vector index manager (EDD §5). Index maintenance hooks (no search orchestration).

The HNSW index is declared on the ORM model (Phase 2.2) and created by migrations. This
manager provides operational hooks — rebuild/analyze and a blue/green reindex seam
(EDD §5) used when the embedding model changes. Real reindex runs as a governed migration
/ worker in a later phase; here we expose the interface + ANALYZE hook.
"""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


class IndexManager:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def analyze_embeddings(self) -> None:
        """Refresh planner statistics after bulk embedding (EDD §11 ANALYZE guidance)."""
        await self._session.execute(text("ANALYZE embeddings"))

    async def set_hnsw_ef_search(self, ef_search: int) -> None:
        """Tune HNSW query-time recall/latency (EDD §5). Session-scoped GUC."""
        await self._session.execute(text(f"SET hnsw.ef_search = {int(ef_search)}"))
