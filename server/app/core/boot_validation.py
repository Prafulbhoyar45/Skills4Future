"""Boot-time validation of the AI runtime (operational safeguard — no design change).

The 2026-07-24 outage was made possible by three things that a running service silently
tolerated:

* an embedding provider with no real adapter fell back to a deterministic mock, so a
  mis-set provider produced plausible-looking vectors instead of an error;
* nothing checked that the runtime embedding model matched the model that produced the
  131 stored vectors, so a provider swap would have compared vectors across incompatible
  spaces and returned confidently-cited nonsense;
* nothing verified at startup that the embedding provider could actually be used.

These checks run once, at startup. Two severities, chosen deliberately:

**FATAL — refuse to start.** Misconfiguration that can only produce wrong answers:
unknown/unsupported provider, missing credentials, mock embeddings in production, or a
runtime embedding model incompatible with the stored vectors. None of these self-heal, and
serving traffic under them is worse than not starting.

**NON-FATAL — start, but report NOT READY.** Provider quota exhaustion. It is transient
and self-healing; refusing to start would crash-loop the service and prevent it from
recovering when the window resets. Readiness carries the truth instead.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from app.logging import LogChannel, get_logger

_log = get_logger(LogChannel.APPLICATION)

# Providers with a real embedding adapter. Keep in step with build_embedding_adapter.
# 'openai' is implemented but NOT active — it becomes usable only when explicitly selected,
# so procurement is a configuration change rather than a code change (ADR-015).
# 'ollama' is Embedding Space Contract v2 — self-hosted, no cloud dependency (ADR-016).
SUPPORTED_EMBEDDING_PROVIDERS = frozenset({"gemini", "openai", "ollama"})

# Providers authenticated by an API key. Self-hosted providers are reached over the network
# and have no credential to validate — requiring one would make a correct configuration
# fail startup.
KEYED_EMBEDDING_PROVIDERS = frozenset({"gemini", "openai"})
# Providers with a real chat adapter.
SUPPORTED_GENERATION_PROVIDERS = frozenset({"gemini", "grok"})


class BootValidationError(RuntimeError):
    """Fatal misconfiguration — the service must not start."""


@dataclass
class BootValidationResult:
    fatal: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    checks: list[tuple[str, str, str | None]] = field(default_factory=list)  # name, status, detail

    def record(self, name: str, status: str, detail: str | None = None) -> None:
        self.checks.append((name, status, detail))

    @property
    def ok(self) -> bool:
        return not self.fatal


# ------------------------------------------------------------------ individual checks
def validate_provider_selection(result: BootValidationResult) -> None:
    """Unknown / unsupported provider, and missing credentials, are fatal."""
    from app.config import get_settings
    from app.infrastructure.persistence.enums import ProviderType

    ai = get_settings().ai
    known = {p.value for p in ProviderType}

    embedding_credential = {
        "gemini": ai.gemini_api_key,
        "openai": ai.openai_api_key,
    }.get(ai.embedding_provider)

    for role, configured, supported, key in (
        ("embedding", ai.embedding_provider, SUPPORTED_EMBEDDING_PROVIDERS, embedding_credential),
        ("generation", ai.llm_provider, SUPPORTED_GENERATION_PROVIDERS, None),
    ):
        if configured not in known:
            result.fatal.append(
                f"{role} provider '{configured}' is not a known provider (known: {sorted(known)})"
            )
            result.record(f"{role}_provider_known", "fail", configured)
            continue
        result.record(f"{role}_provider_known", "pass", configured)

        if configured not in supported:
            result.fatal.append(
                f"{role} provider '{configured}' has no real adapter "
                f"(supported: {sorted(supported)}). Refusing to start rather than "
                f"degrade to a substitute provider."
            )
            result.record(f"{role}_provider_supported", "fail", configured)
            continue
        result.record(f"{role}_provider_supported", "pass", configured)

        # Self-hosted embedding providers have no API key; reachability is checked by the
        # capability probe and readiness instead.
        if role == "embedding" and configured not in KEYED_EMBEDDING_PROVIDERS:
            result.record("embedding_credential_present", "pass", "self-hosted (no key)")
            continue

        # Credential presence (never the value).
        cred = key if role == "embedding" else _generation_credential(ai)
        if not cred:
            result.fatal.append(f"{role} provider '{configured}' has no API credential configured")
            result.record(f"{role}_credential_present", "fail", None)
        else:
            result.record(f"{role}_credential_present", "pass", "present")


def _generation_credential(ai) -> str | None:  # type: ignore[no-untyped-def]
    return {"grok": ai.grok_api_key, "gemini": ai.gemini_api_key}.get(ai.llm_provider)


def validate_mock_providers_disabled(result: BootValidationResult) -> None:
    """MockEmbeddingProvider must be unreachable in production."""
    from app.config import Environment, get_settings

    settings = get_settings()
    if settings.ai.allow_mock_embeddings and settings.environment is Environment.PRODUCTION:
        result.fatal.append(
            "S4F_AI_ALLOW_MOCK_EMBEDDINGS is enabled in production — mock vectors would "
            "silently corrupt retrieval and any embeddings written by the ingestion loader"
        )
        result.record("mock_embeddings_disabled", "fail", "enabled in production")
        return
    if settings.ai.allow_mock_embeddings:
        result.warnings.append(
            f"mock embeddings are ENABLED (environment={settings.environment.value})"
        )
        result.record("mock_embeddings_disabled", "warn", "enabled (non-production)")
        return
    result.record("mock_embeddings_disabled", "pass", "disabled")


async def validate_vector_space_compatibility(result: BootValidationResult) -> None:
    """The runtime embedding model must match the model that produced the stored vectors.

    Comparing a query vector from model A against document vectors from model B is not an
    error at any layer — pgvector happily returns an ordering — so nothing downstream can
    detect it. The result is confidently-cited nonsense. This is the one mismatch that
    must be caught before the first request.
    """
    from app.ai.embeddings.space import runtime_embedding_space, vector_column_for
    from app.ai.embeddings.space_repository import (
        VECTOR_INDEX_NAME,
        column_dimension,
        index_metric,
        load_active_kb,
    )
    from app.infrastructure.persistence.engine import get_engine

    runtime = runtime_embedding_space()

    # ADR-016: a width with no per-space column cannot be stored or searched at all. This
    # must be FATAL, not "check skipped" — otherwise a mis-set dimension slips past startup
    # and every query fails later with an obscure attribute error.
    try:
        vector_column_for(runtime.dimension)
    except ValueError as exc:
        result.fatal.append(str(exc))
        result.record("embedding_index_compatible", "fail", f"dimension={runtime.dimension}")
        return

    try:
        async with get_engine().connect() as conn:
            active = await load_active_kb(conn)
            # ADR-016: verify the per-space column for THIS runtime's width, not a single
            # global vector column — each embedding space has its own storage and index.
            physical_dim = await column_dimension(conn, runtime.dimension)
            physical_metric = await index_metric(conn, runtime.dimension)
    except Exception as exc:
        # The database being unreachable is the database check's business, not ours.
        result.warnings.append(f"embedding-space check skipped: {type(exc).__name__}")
        result.record("embedding_space_compatible", "skip", str(exc)[:100])
        return

    # ---- 1. physical storage must match the configured geometry --------------------
    # Checked before the KB comparison: if the column or index disagrees with config,
    # every space id computed from that config is meaningless.
    if physical_dim is not None and physical_dim != runtime.dimension:
        result.fatal.append(
            f"embeddings.vector is vector({physical_dim}) but the runtime is configured for "
            f"{runtime.dimension} dimensions"
        )
        result.record("embedding_index_compatible", "fail", f"column={physical_dim}")
        return
    if physical_metric is not None and physical_metric is not runtime.metric:
        result.fatal.append(
            f"ANN index {VECTOR_INDEX_NAME} was built with {physical_metric.pgvector_ops} "
            f"({physical_metric.value}) but the runtime is configured for "
            f"{runtime.metric.value}. Every search would use the wrong geometry."
        )
        result.record("embedding_index_compatible", "fail", physical_metric.value)
        return
    result.record(
        "embedding_index_compatible",
        "pass",
        f"vector({physical_dim}) / {(physical_metric or runtime.metric).pgvector_ops}",
    )

    # ---- 2. the active KB must occupy the space this runtime produces ---------------
    if active is None:
        result.warnings.append("no active KB version — embedding space unverified")
        result.record("embedding_space_compatible", "skip", "no active KB version")
        return
    if active.space is None:
        result.fatal.append(
            f"active KB version {active.version_number} has no determinable embedding space "
            f"(no vectors, or vectors from more than one model). Refusing to serve rather "
            f"than guess which geometry its vectors occupy."
        )
        result.record("embedding_space_compatible", "fail", "indeterminate space")
        return
    if not runtime.is_compatible_with(active.space):
        result.fatal.append(
            f"embedding space mismatch: runtime={runtime.describe()} "
            f"active_kb_v{active.version_number}={active.space.describe()} "
            f"(source: {active.space_source}). Comparing vectors across spaces returns "
            f"plausible but wrong chunks and cannot be detected downstream."
        )
        result.record(
            "embedding_space_compatible",
            "fail",
            f"{runtime.space_id} != " f"{active.space.space_id}",
        )
        return
    result.record(
        "embedding_space_compatible",
        "pass",
        f"{runtime.describe()} (kb v{active.version_number}, {active.space_source})",
    )


async def verify_embedding_capability(result: BootValidationResult) -> None:
    """One real embedding call, to establish ground truth before serving traffic.

    Costs a single request out of the daily allowance — cheap next to shipping a service
    whose readiness cannot distinguish "healthy" from "quota-dead". Quota exhaustion here
    is NON-fatal: it is transient, and the recorded outcome makes readiness report NOT
    READY until it clears.
    """
    from app.ai.providers.adapters import build_embedding_adapter
    from app.ai.providers.status import FailureKind, classify_failure
    from app.config import get_settings
    from app.infrastructure.persistence.enums import ProviderType

    ai = get_settings().ai
    try:
        adapter = build_embedding_adapter(ProviderType(ai.embedding_provider))
        vector = (await adapter.embed(["readiness probe"], model=ai.embedding_model))[0]
    except Exception as exc:
        kind, detail = classify_failure(exc)
        if kind is FailureKind.QUOTA_EXHAUSTED:
            result.warnings.append(
                f"embedding provider '{ai.embedding_provider}' is quota-exhausted at boot — "
                f"service will start but report NOT READY until the window resets"
            )
            result.record("embedding_capability", "warn", "quota exhausted")
        else:
            result.fatal.append(
                f"embedding provider '{ai.embedding_provider}' is unusable: {kind.value} ({detail})"
            )
            result.record("embedding_capability", "fail", f"{kind.value}: {detail}")
        return

    expected = get_settings().database.embedding_dimension
    if len(vector) != expected:
        result.fatal.append(
            f"embedding provider returned {len(vector)} dimensions, schema requires {expected}"
        )
        result.record("embedding_capability", "fail", f"dim {len(vector)} != {expected}")
        return
    result.record("embedding_capability", "pass", f"dim {len(vector)}")


async def verify_generation_capability(result: BootValidationResult) -> None:
    """One minimal generation call (~40 tokens) to establish ground truth.

    The generation outage was invisible to a naive probe: with 20 tokens of daily budget
    left, a small request returned 200 while every real RAG prompt was rejected. A cheap
    probe therefore cannot prove capacity — but it does record the provider's own
    ``x-ratelimit-*`` headers, which is what makes remaining budget observable at all.
    """
    from app.ai.providers.adapters import build_llm_adapter
    from app.ai.providers.base import GenerationParams
    from app.ai.providers.status import FailureKind, classify_failure
    from app.config import get_settings
    from app.infrastructure.persistence.enums import ProviderType

    ai = get_settings().ai
    try:
        adapter = build_llm_adapter(ProviderType(ai.llm_provider))
        await adapter.generate(
            "ok", GenerationParams(model=ai.chat_model, temperature=0.0, max_output_tokens=4)
        )
    except Exception as exc:
        kind, detail = classify_failure(exc)
        if kind is FailureKind.QUOTA_EXHAUSTED:
            result.warnings.append(
                f"generation provider '{ai.llm_provider}' is quota-exhausted at boot — "
                f"service will start but report NOT READY until the window resets"
            )
            result.record("generation_capability", "warn", "quota exhausted")
        else:
            result.fatal.append(
                f"generation provider '{ai.llm_provider}' is unusable: {kind.value} ({detail})"
            )
            result.record("generation_capability", "fail", f"{kind.value}: {detail}")
        return
    result.record("generation_capability", "pass", ai.chat_model)


# ------------------------------------------------------------------ orchestration
async def validate_boot(*, verify_capability: bool = True) -> BootValidationResult:
    """Run every boot check. Raises nothing — the caller decides what to do."""
    result = BootValidationResult()
    validate_provider_selection(result)
    validate_mock_providers_disabled(result)
    _validate_credential_isolation(result)
    await validate_vector_space_compatibility(result)
    if verify_capability and result.ok:
        await verify_embedding_capability(result)
        await verify_generation_capability(result)
    return result


def _validate_credential_isolation(result: BootValidationResult) -> None:
    from app.config import CredentialProfile, Environment, get_settings

    settings = get_settings()
    profile = settings.ai.credential_profile
    if (
        settings.environment is Environment.PRODUCTION
        and profile is not CredentialProfile.PRODUCTION
    ):
        result.fatal.append(
            f"environment=production but credential profile is '{profile.value}' — refusing "
            f"to serve production traffic on non-production credentials"
        )
        result.record("credential_profile", "fail", profile.value)
        return
    result.record("credential_profile", "pass", profile.value)


async def enforce_boot_validation(*, verify_capability: bool = True) -> BootValidationResult:
    """Run the checks, log the outcome, and abort startup on a fatal finding."""
    result = await validate_boot(verify_capability=verify_capability)
    for name, status, detail in result.checks:
        _log.info(
            "boot.validation.check",
            extra={
                "event": "boot.validation.check",
                "check": name,
                "status": status,
                "detail": detail,
            },
        )
    for warning in result.warnings:
        _log.warning(
            "boot.validation.warning", extra={"event": "boot.validation.warning", "detail": warning}
        )
    if result.fatal:
        for problem in result.fatal:
            _log.error(
                "boot.validation.fatal", extra={"event": "boot.validation.fatal", "detail": problem}
            )
        raise BootValidationError("; ".join(result.fatal))
    return result


__all__ = [
    "SUPPORTED_EMBEDDING_PROVIDERS",
    "SUPPORTED_GENERATION_PROVIDERS",
    "BootValidationError",
    "BootValidationResult",
    "enforce_boot_validation",
    "validate_boot",
    "validate_mock_providers_disabled",
    "validate_provider_selection",
    "validate_vector_space_compatibility",
    "verify_embedding_capability",
    "verify_generation_capability",
]
