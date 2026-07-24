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
from app.ai.prompting import PromptManager
from app.ai.providers import ProviderRouter
from app.ai.providers.base import EmbeddingProvider
from app.ai.reranking import HeuristicReranker
from app.ai.retrieval import VectorRetriever, VectorStore
from app.ai.telemetry import AIMetrics
from app.ai.tokenization import Tokenizer
from app.logging.context import correlation_id_var, trace_id_var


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
        final = await self._graph.ainvoke(state)
        return final["result"]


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
        retriever=VectorRetriever(embedding_service, VectorStore(session)),
        reranker=HeuristicReranker(),
        grounding_gate=GroundingGate(threshold=ai.grounding_threshold),
        prompt_manager=PromptManager(),
        provider_router=provider_router,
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
