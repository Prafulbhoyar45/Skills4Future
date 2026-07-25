"""Dependency health for the AI runtime — provider, knowledge base and vector search.

Written after the 2026-07-24 outage, in which readiness reported UP while the assistant
could not answer a single question. Readiness only knew about configuration and the
database; the embedding provider — the component that was actually down — was not
represented at all.

Two rules shape this module:

1. **Never spend scarce quota to answer "are you healthy?"** The embedding budget that
   failed was 1000 requests/day; a probe that called ``embed_content`` would compete with
   real traffic and could itself cause the outage it is meant to detect. Reachability and
   capability are therefore established with calls the providers do not meter
   (``list_models`` / ``GET /models``), and quota availability is established from the
   outcomes of real traffic recorded in ``ProviderStatusRegistry``.

2. **Evidence from real traffic outranks any probe.** A provider whose last real call was
   quota-rejected is DOWN even though its ``list_models`` call still succeeds — which is
   exactly the state observed during the outage.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass

from app.ai.providers.status import (
    FailureKind,
    ProviderRole,
    get_provider_status_registry,
)
from app.health.checks import ComponentHealth, ComponentStatus

# Capability probes hit the network, so cache them briefly: readiness is polled
# frequently by orchestrators and must stay cheap.
CAPABILITY_PROBE_TTL_SECONDS = 60.0

_STATUS_MAP = {
    "up": ComponentStatus.UP,
    "degraded": ComponentStatus.DEGRADED,
    "down": ComponentStatus.DOWN,
}


@dataclass
class _CachedProbe:
    at: float
    ok: bool
    detail: str | None


_probe_cache: dict[str, _CachedProbe] = {}


def reset_probe_cache() -> None:
    """Test hook."""
    _probe_cache.clear()


def _cached(key: str, ttl: float) -> _CachedProbe | None:
    hit = _probe_cache.get(key)
    if hit is not None and (time.monotonic() - hit.at) < ttl:
        return hit
    return None


# --------------------------------------------------------------------------- capability probes
def probe_embedding_capability() -> tuple[bool, str | None]:
    """Quota-free: does the credential work, and does the configured model exist?

    Uses ``list_models``, which is not billed against the embedding request quota — proven
    during the outage, when ``list_models`` returned 56 models while every
    ``embed_content`` call was rejected with ResourceExhausted.
    """
    from app.config import get_settings

    ai = get_settings().ai
    if ai.embedding_provider == "openai":
        return _probe_openai_models(ai)
    if ai.embedding_provider == "ollama":
        return _probe_ollama_models(ai)
    if ai.embedding_provider != "gemini":
        return False, f"no capability probe for embedding provider '{ai.embedding_provider}'"
    try:
        from app.ai.providers.adapters import _gemini_configure

        genai = _gemini_configure()
        names = {m.name for m in genai.list_models()}
    except Exception as exc:
        return False, f"{type(exc).__name__}: {str(exc)[:120]}"
    wanted = ai.embedding_model
    if not any(n == wanted or n == f"models/{wanted}" for n in names):
        return False, f"configured embedding model '{wanted}' not offered by provider"
    return True, None


def _probe_ollama_models(ai) -> tuple[bool, str | None]:  # type: ignore[no-untyped-def]
    """Self-hosted reachability + model presence. No quota exists to protect (ADR-016)."""
    try:
        import httpx

        resp = httpx.get(f"{ai.ollama_base_url.rstrip('/')}/api/tags", timeout=10.0)
    except Exception as exc:
        return False, f"{type(exc).__name__}: {str(exc)[:120]}"
    if resp.status_code != 200:
        return False, f"HTTP {resp.status_code}"
    # Ollama reports tags as "name:tag"; the configured model may omit the tag.
    names = {m.get("name", "") for m in (resp.json().get("models") or [])}
    wanted = ai.embedding_model
    if not any(n == wanted or n.split(":")[0] == wanted for n in names):
        return False, f"model '{wanted}' not pulled on the Ollama service"
    return True, None


def _probe_openai_models(ai) -> tuple[bool, str | None]:  # type: ignore[no-untyped-def]
    """Quota-free: ``GET /models`` is not billed against the embeddings budget."""
    if not ai.openai_api_key:
        return False, "no API key configured"
    try:
        import httpx

        resp = httpx.get(
            f"{ai.openai_base_url.rstrip('/')}/models",
            headers={"Authorization": f"Bearer {ai.openai_api_key}"},
            timeout=10.0,
        )
    except Exception as exc:
        return False, f"{type(exc).__name__}: {str(exc)[:120]}"
    if resp.status_code != 200:
        return False, f"HTTP {resp.status_code}"
    ids = {m.get("id") for m in (resp.json().get("data") or [])}
    if ai.embedding_model not in ids:
        return False, f"configured embedding model '{ai.embedding_model}' not offered"
    return True, None


def probe_generation_capability() -> tuple[bool, str | None]:
    """Quota-free: ``GET /models`` returns no ``x-ratelimit-*`` headers (verified)."""
    from app.config import get_settings

    ai = get_settings().ai
    if ai.llm_provider != "grok":
        return False, f"no capability probe for generation provider '{ai.llm_provider}'"
    if not ai.grok_api_key:
        return False, "no API key configured"
    try:
        import httpx

        resp = httpx.get(
            f"{ai.grok_base_url.rstrip('/')}/models",
            headers={"Authorization": f"Bearer {ai.grok_api_key}"},
            timeout=10.0,
        )
    except Exception as exc:
        return False, f"{type(exc).__name__}: {str(exc)[:120]}"
    if resp.status_code != 200:
        return False, f"HTTP {resp.status_code}"
    ids = {m.get("id") for m in (resp.json().get("data") or [])}
    if ai.chat_model not in ids:
        return False, f"configured chat model '{ai.chat_model}' not offered by provider"
    return True, None


def _provider_component(
    name: str,
    role: ProviderRole,
    provider: str,
    probe: Callable[[], tuple[bool, str | None]],
    *,
    use_probe: bool,
    ttl: float,
) -> ComponentHealth:
    """Combine recorded traffic evidence with a quota-free capability probe."""
    status = get_provider_status_registry().get(role, provider)
    if status is not None:
        state, detail = status.health()
        if state != "unknown":
            # Real traffic has spoken. Never override it with a probe.
            return ComponentHealth(name, _STATUS_MAP[state], detail)

    if not use_probe:
        return ComponentHealth(name, ComponentStatus.DEGRADED, "no calls observed; probe disabled")

    cached = _cached(name, ttl)
    if cached is None:
        ok, detail = probe()
        cached = _CachedProbe(time.monotonic(), ok, detail)
        _probe_cache[name] = cached
    if cached.ok:
        # Deliberately DEGRADED, not UP. A capability probe proves the credential and the
        # model, but it CANNOT prove quota — during the outage `list_models` succeeded
        # while every embed call was rejected. Claiming UP here would recreate exactly the
        # lie this module exists to prevent. Boot validation issues one real call so this
        # branch is normally unreachable in a running service.
        return ComponentHealth(
            name, ComponentStatus.DEGRADED, "capability ok; quota unverified (no calls observed)"
        )
    return ComponentHealth(name, ComponentStatus.DOWN, cached.detail)


def check_embedding_provider(
    *, use_probe: bool = True, ttl: float = CAPABILITY_PROBE_TTL_SECONDS
) -> ComponentHealth:
    from app.config import get_settings

    return _provider_component(
        "embedding_provider",
        ProviderRole.EMBEDDING,
        get_settings().ai.embedding_provider,
        probe_embedding_capability,
        use_probe=use_probe,
        ttl=ttl,
    )


def check_generation_provider(
    *, use_probe: bool = True, ttl: float = CAPABILITY_PROBE_TTL_SECONDS
) -> ComponentHealth:
    from app.config import get_settings

    return _provider_component(
        "generation_provider",
        ProviderRole.GENERATION,
        get_settings().ai.llm_provider,
        probe_generation_capability,
        use_probe=use_probe,
        ttl=ttl,
    )


async def _embedding_space_problem() -> str | None:
    """Return a description if the active KB's space is unusable by this runtime, else None."""
    from app.ai.embeddings.space import runtime_embedding_space
    from app.ai.embeddings.space_repository import load_active_kb
    from app.infrastructure.persistence.engine import get_engine

    try:
        async with get_engine().connect() as conn:
            active = await load_active_kb(conn)
    except Exception:
        return None  # database health is the database check's business
    if active is None:
        return None
    runtime = runtime_embedding_space()
    if active.space is None:
        return f"active KB v{active.version_number} has an indeterminate embedding space"
    if not runtime.is_compatible_with(active.space):
        return (
            f"embedding space mismatch: runtime={runtime.space_id} "
            f"active_kb_v{active.version_number}={active.space.space_id}"
        )
    return None


# --------------------------------------------------------------------------- data-plane checks
async def check_knowledge_base() -> ComponentHealth:
    """An active KB version must exist and carry chunks with embeddings."""
    try:
        from sqlalchemy import text

        from app.infrastructure.persistence.engine import get_engine

        async with get_engine().connect() as conn:
            row = (
                await conn.execute(
                    text(
                        "SELECT v.id::text, "
                        "  (SELECT count(*) FROM chunks c WHERE c.kb_version_id = v.id), "
                        "  (SELECT count(*) FROM embeddings e JOIN chunks c2 "
                        "     ON c2.id = e.chunk_id WHERE c2.kb_version_id = v.id) "
                        "FROM kb_versions v WHERE v.is_active LIMIT 1"
                    )
                )
            ).first()
    except Exception as exc:
        return ComponentHealth("knowledge_base", ComponentStatus.DOWN, str(exc)[:160])

    if row is None:
        return ComponentHealth("knowledge_base", ComponentStatus.DOWN, "no active KB version")

    # ADR-015: a KB whose vectors occupy a different embedding space than this runtime
    # produces is unusable, however healthy its counts look. Report DOWN so the service is
    # NOT READY rather than serving cross-space results.
    space_problem = await _embedding_space_problem()
    if space_problem is not None:
        return ComponentHealth("knowledge_base", ComponentStatus.DOWN, space_problem)

    version_id, chunks, embeddings = row[0], int(row[1]), int(row[2])
    if chunks == 0:
        return ComponentHealth(
            "knowledge_base", ComponentStatus.DOWN, f"active version {version_id[:8]} has 0 chunks"
        )
    if embeddings < chunks:
        return ComponentHealth(
            "knowledge_base",
            ComponentStatus.DEGRADED,
            f"{embeddings}/{chunks} chunks embedded on version {version_id[:8]}",
        )
    return ComponentHealth(
        "knowledge_base",
        ComponentStatus.UP,
        f"version {version_id[:8]}: {chunks} chunks, {embeddings} embeddings",
    )


async def check_vector_search() -> ComponentHealth:
    """pgvector must be installed AND an actual ANN search must execute.

    Runs a real similarity ordering against a stored vector — no embedding API call, so
    this costs nothing in provider quota while still exercising the operator and index.
    """
    try:
        from sqlalchemy import text

        from app.infrastructure.persistence.engine import get_engine

        async with get_engine().connect() as conn:
            has_ext = bool(
                (
                    await conn.execute(
                        text("SELECT count(*) FROM pg_extension WHERE extname='vector'")
                    )
                ).scalar()
            )
            if not has_ext:
                return ComponentHealth(
                    "vector_search", ComponentStatus.DOWN, "pgvector extension missing"
                )
            hits = (
                await conn.execute(
                    text(
                        "SELECT count(*) FROM (SELECT e.chunk_id FROM embeddings e "
                        "ORDER BY e.vector <=> (SELECT vector FROM embeddings LIMIT 1) "
                        "LIMIT 5) s"
                    )
                )
            ).scalar()
    except Exception as exc:
        return ComponentHealth("vector_search", ComponentStatus.DOWN, str(exc)[:160])

    if not hits:
        return ComponentHealth(
            "vector_search", ComponentStatus.DOWN, "similarity search returned 0"
        )
    return ComponentHealth("vector_search", ComponentStatus.UP, f"ANN search returned {hits}")


def quota_summary() -> list[dict[str, object]]:
    """Provider quota/failure evidence for metrics and the ops endpoint."""
    return get_provider_status_registry().snapshot()


__all__ = [
    "CAPABILITY_PROBE_TTL_SECONDS",
    "FailureKind",
    "check_embedding_provider",
    "check_generation_provider",
    "check_knowledge_base",
    "check_vector_search",
    "probe_embedding_capability",
    "probe_generation_capability",
    "quota_summary",
    "reset_probe_cache",
]
