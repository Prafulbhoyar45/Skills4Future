"""AI orchestrator facade (AICD §7, LLD §7).

The single clean entrypoint the API layer (Phase 2.6) will consume: given an
``AnswerRequest`` it runs the LangGraph grounding pipeline and returns a fully-provenanced
``AnswerResult`` (answer or abstention). It assembles the dependency container from settings
(provider-independent) and a request-scoped DB session (for retrieval).

This is NOT a public/REST API — it is an internal port. Components are injectable for
testing (mock provider/embedder). Persistence of the interaction (audit + memory) is
performed by the API layer's use-case in a later phase; the orchestrator returns the result.
"""

from __future__ import annotations

import os

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.citations import CitationGenerator, CitationResolver
from app.ai.confidence import ConfidenceCalculator, ThresholdModel
from app.ai.contracts import AnswerRequest, AnswerResult
from app.ai.embeddings import EmbeddingService
from app.ai.embeddings.space_guard import get_embedding_space_guard
from app.ai.graph.deps import GraphConfig, GraphDependencies
from app.ai.graph.state import initial_state
from app.ai.guardrails import (
    GroundingGate,
    HallucinationGuard,
    InputValidator,
    PolicyEngine,
    ResponseValidator,
)
from app.ai.language import LanguageRouter
from app.ai.orchestrator.hybrid import general_ai_answer, is_fallback_eligible
from app.ai.prompting import PromptManager
from app.ai.providers import ProviderRouter
from app.ai.providers.base import EmbeddingProvider
from app.ai.reranking import HeuristicReranker
from app.ai.retrieval import VectorRetriever, VectorStore
from app.ai.telemetry import AIMetrics
from app.ai.tokenization import Tokenizer
from app.logging.context import correlation_id_var, trace_id_var
from app.observability.query_diagnostics import (
    current_diagnostics,
    emit_query_diagnostics,
    start_query_diagnostics,
)


def _ai_settings():  # type: ignore[no-untyped-def]
    from app.config import get_settings

    return get_settings().ai


class _TimedRetriever:
    """Transparent timing proxy around the retriever.

    Deliberately a wrapper rather than an edit to ``VectorRetriever``: retrieval is frozen,
    and instrumentation must not reach inside it. Delegates everything it does not time.
    """

    def __init__(self, inner) -> None:  # type: ignore[no-untyped-def]
        self._inner = inner

    def __getattr__(self, name: str):  # type: ignore[no-untyped-def]
        return getattr(self._inner, name)

    async def retrieve(self, query, flt, *, top_k):  # type: ignore[no-untyped-def]
        import time as _time

        started = _time.perf_counter()
        try:
            out = await self._inner.retrieve(query, flt, top_k=top_k)
        except BaseException:
            diag = current_diagnostics()
            if diag is not None:
                diag.note_retrieval(ms=(_time.perf_counter() - started) * 1000, count=None)
            raise
        diag = current_diagnostics()
        if diag is not None:
            diag.note_retrieval(ms=(_time.perf_counter() - started) * 1000, count=len(out))
        return out


class _TimedProviderRouter:
    """Transparent timing proxy around the provider router (same rationale as above)."""

    def __init__(self, inner) -> None:  # type: ignore[no-untyped-def]
        self._inner = inner

    def __getattr__(self, name: str):  # type: ignore[no-untyped-def]
        return getattr(self._inner, name)

    async def generate(self, prompt, params):  # type: ignore[no-untyped-def]
        import time as _time

        started = _time.perf_counter()
        try:
            completion = await self._inner.generate(prompt, params)
        except BaseException:
            diag = current_diagnostics()
            if diag is not None:
                diag.note_generation(ms=(_time.perf_counter() - started) * 1000)
            raise
        diag = current_diagnostics()
        if diag is not None:
            diag.note_generation(
                ms=(_time.perf_counter() - started) * 1000,
                model=getattr(completion, "model", None),
            )
        return completion


class AIOrchestrator:
    """Facade over the grounding graph (grounded-or-abstain guaranteed)."""

    def __init__(self, deps: GraphDependencies) -> None:
        self._deps = deps
        # Import here so importing the orchestrator module doesn't hard-require LangGraph
        # until a graph is actually built (keeps unit tests of components lightweight).
        from app.ai.graph.builder import build_graph

        self._graph = build_graph(deps)

    async def answer(self, request: AnswerRequest) -> AnswerResult:
        state = initial_state(
            query=request.query,
            role=request.role,
            user_id=request.user_id,
            session_id=request.session_id,
            language_override=request.language,
            correlation_id=correlation_id_var.get(),
            trace_id=trace_id_var.get(),
        )
        # One structured diagnostic record per query (operational observability only —
        # the graph, its state and its routing are untouched). Populated by the timing
        # proxies installed in build_orchestrator and by the provider status registry.
        diag = start_query_diagnostics(str(request.session_id) if request.session_id else None)
        settings_ai = _ai_settings()
        diag.embedding_provider = settings_ai.embedding_provider
        diag.generation_provider = settings_ai.llm_provider
        # ADR-015 TASK 2: refuse before retrieval if this process would embed the query in a
        # different space than the active KB's vectors occupy. Covers a KB activated after
        # startup; cached, so steady-state cost is zero queries. Deliberately raises rather
        # than abstaining — an abstention would imply the knowledge base lacks the answer,
        # when in fact the platform is misconfigured.
        space = await get_embedding_space_guard().check()
        diag.embedding_space_id = space.space_id
        try:
            final = await self._graph.ainvoke(state)
        except Exception:
            emit_query_diagnostics(diag)
            raise
        result: AnswerResult = final["result"]

        # Hybrid Chat Mode: if the KB abstained ONLY for lack of coverage, answer from
        # general knowledge instead of refusing. The graph, retrieval, grounding and the
        # runtime guard are untouched; this is a post-graph fallback that only ever fires on
        # coverage-driven abstentions and never fabricates citations.
        if is_fallback_eligible(result, enabled=settings_ai.hybrid_chat_enabled):
            result = await general_ai_answer(
                request.query,
                original=result,
                provider_router=self._deps.provider_router,
                chat_model=self._deps.config.chat_model,
            )

        diag.answer_source = result.answer_source.value
        diag.kb_version_id = str(result.kb_version_id) if result.kb_version_id else None
        diag.outcome = result.outcome.value
        reason = getattr(result, "abstention_reason", None)
        diag.abstention_reason = reason.value if reason is not None else None
        diag.confidence = result.confidence
        diag.citations = len(result.citations)
        diag.reranked_chunks = len(final.get("reranked") or []) or None
        emit_query_diagnostics(diag)
        return result


def build_orchestrator(
    session: AsyncSession,
    *,
    provider_router: ProviderRouter,
    embedding_provider: EmbeddingProvider,
) -> AIOrchestrator:
    """Assemble the orchestrator + all AI components from settings (config-driven)."""
    from app.config import get_settings

    ai = get_settings().ai
    db = get_settings().database

    embedding_service = EmbeddingService(
        embedding_provider,
        model=ai.embedding_model,
        expected_dimension=db.embedding_dimension,
        max_retries=ai.max_retries,
    )
    deps = GraphDependencies(
        # Timing proxies only — the wrapped components are unchanged and unaware.
        retriever=_TimedRetriever(VectorRetriever(embedding_service, VectorStore(session))),
        reranker=HeuristicReranker(),
        grounding_gate=GroundingGate(threshold=ai.grounding_threshold),
        prompt_manager=PromptManager(),
        provider_router=_TimedProviderRouter(provider_router),
        hallucination_guard=HallucinationGuard(threshold=ai.faithfulness_threshold),
        response_validator=ResponseValidator(),
        input_validator=InputValidator(),
        policy_engine=PolicyEngine(),
        citation_generator=CitationGenerator(),
        citation_resolver=CitationResolver(),
        confidence=ConfidenceCalculator(),
        threshold=ThresholdModel(abstention_threshold=ai.abstention_confidence_threshold),
        language_router=LanguageRouter(),
        tokenizer=Tokenizer(),
        metrics=AIMetrics(),
        config=GraphConfig(
            retrieval_top_k=ai.retrieval_top_k,
            rerank_top_k=ai.rerank_top_k,
            max_context_tokens=ai.max_context_tokens,
            chat_model=ai.chat_model,
            # RC3: runtime injection enforcement, operator-configurable without a code change.
            injection_enforcement_enabled=(
                os.getenv("S4F_AI_INJECTION_ENFORCE", "true").lower() != "false"
            ),
        ),
    )
    return AIOrchestrator(deps)
