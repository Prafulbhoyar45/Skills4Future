"""Admin Analytics API (AICD §4) — ADDITIVE, read-only. Requires ADMINISTRATOR role; students and
trainers are rejected. Every figure comes from real stored data via ``AnalyticsService`` (or a live
health probe). Nothing is fabricated; unstored metrics come back ``null`` for an honest empty state.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import text

from app.api.deps import SessionDep
from app.api.v1.dependencies import require_roles
from app.api.v1.security import Principal
from app.business.analytics import AnalyticsService
from app.config import get_settings
from app.infrastructure.persistence.enums import RoleType

router = APIRouter(prefix="/analytics", tags=["analytics"])
_ADMIN = require_roles(RoleType.ADMINISTRATOR)

_RANGES = ("today", "7d", "30d", "all")


@router.get("/dashboard", summary="Admin analytics dashboard (real stored data)")
async def dashboard(
    principal: Annotated[Principal, Depends(_ADMIN)],
    session: SessionDep,
    range: Annotated[str, Query(pattern="^(today|7d|30d|all)$")] = "7d",
) -> dict:
    return await AnalyticsService(session).dashboard(range_key=range)


@router.get("/health", summary="Live system health (backend / DB / vector store / providers / KB)")
async def system_health(
    principal: Annotated[Principal, Depends(_ADMIN)],
    session: SessionDep,
) -> dict:
    s = get_settings()

    async def _probe(coro):
        try:
            return await coro, None
        except Exception as exc:  # noqa: BLE001
            return None, f"{type(exc).__name__}: {exc}"[:120]

    # Database
    db_ok = True
    try:
        await session.execute(text("SELECT 1"))
    except Exception:  # noqa: BLE001
        db_ok = False

    # Vector store + KB (real queries)
    try:
        vec_rows = (await session.execute(text("SELECT count(*) FROM embeddings"))).scalar() or 0
    except Exception:  # noqa: BLE001
        vec_rows = None
    try:
        kb = (await session.execute(text(
            "SELECT version_number, embedding_space_id FROM kb_versions WHERE is_active=true"
        ))).mappings().first()
    except Exception:  # noqa: BLE001
        kb = None

    # Embedding provider (Ollama reachability — no generation cost)
    emb_ok, emb_detail = False, None
    try:
        import httpx

        async with httpx.AsyncClient(timeout=8) as cl:
            r = await cl.get(f"{s.ai.ollama_base_url}/api/tags")
            models = [m["name"] for m in r.json().get("models", [])]
            emb_ok = any(s.ai.embedding_model in m for m in models)
            emb_detail = f"models: {models}"
    except Exception as exc:  # noqa: BLE001
        emb_detail = f"{type(exc).__name__}"

    # LLM provider (breaker snapshot — no generation call)
    llm = {"provider": s.ai.llm_provider, "chat_model": s.ai.chat_model}
    try:
        from app.api.v1.dependencies.services import get_provider_router

        llm["circuit_breakers"] = get_provider_router().health_snapshot()
    except Exception:  # noqa: BLE001
        llm["circuit_breakers"] = {}

    return {
        "backend": {"status": "ok"},
        "database": {"status": "ok" if db_ok else "down"},
        "vector_store": {
            "status": "ok" if (vec_rows or 0) > 0 else ("empty" if vec_rows == 0 else "down"),
            "vectors": vec_rows,
        },
        "knowledge_base": {
            "status": "ok" if kb else "no_active_version",
            "active_version": kb["version_number"] if kb else None,
            "embedding_space": kb["embedding_space_id"] if kb else None,
        },
        "embedding_provider": {
            "status": "ok" if emb_ok else "down", "provider": s.ai.embedding_provider,
            "model": s.ai.embedding_model, "detail": emb_detail,
        },
        "llm_provider": llm,
    }
