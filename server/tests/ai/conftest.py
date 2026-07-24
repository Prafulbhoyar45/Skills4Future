"""AI test fixtures (Phase 2.5, DB-free, no LangGraph, no network).

Builds a ``GraphDependencies`` with a fake retriever + mock LLM, and a ``run_pipeline``
helper that walks the nodes in the exact order the LangGraph builder wires them — so the
grounded-or-abstain invariant is validated deterministically without the LangGraph package
or a database.
"""

from __future__ import annotations

import uuid

import pytest

from app.ai.citations import CitationGenerator, CitationResolver
from app.ai.confidence import ConfidenceCalculator, ThresholdModel
from app.ai.contracts import RetrievedChunk
from app.ai.graph.deps import GraphConfig, GraphDependencies
from app.ai.graph.nodes import GraphNodes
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
from app.ai.providers import MockLLMProvider, ProviderRegistry, ProviderRouter
from app.ai.reranking import HeuristicReranker
from app.ai.telemetry import AIMetrics
from app.ai.tokenization import Tokenizer
from app.infrastructure.persistence.enums import ProviderType, RoleType


class FakeRetriever:
    def __init__(self, chunks: list[RetrievedChunk]) -> None:
        self._chunks = chunks

    async def retrieve(self, query, flt, *, top_k):  # type: ignore[no-untyped-def]
        return self._chunks[:top_k]


def make_chunk(content: str, score: float = 0.9) -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=uuid.uuid4(),
        document_id=uuid.uuid4(),
        kb_version_id=uuid.uuid4(),
        content=content,
        score=score,
    )


def build_deps(chunks: list[RetrievedChunk], *, response: str) -> GraphDependencies:
    registry = ProviderRegistry()
    registry.register_llm(MockLLMProvider(response=response))
    router = ProviderRouter(registry, primary=ProviderType.OLLAMA, fallbacks=[])
    return GraphDependencies(
        retriever=FakeRetriever(chunks),  # type: ignore[arg-type]
        reranker=HeuristicReranker(),
        grounding_gate=GroundingGate(threshold=0.1),
        prompt_manager=PromptManager(),
        provider_router=router,
        hallucination_guard=HallucinationGuard(threshold=0.5),
        response_validator=ResponseValidator(),
        input_validator=InputValidator(),
        policy_engine=PolicyEngine(),
        citation_generator=CitationGenerator(),
        citation_resolver=CitationResolver(),
        confidence=ConfidenceCalculator(),
        threshold=ThresholdModel(abstention_threshold=0.2),
        language_router=LanguageRouter(),
        tokenizer=Tokenizer(),
        metrics=AIMetrics(),
        config=GraphConfig(
            retrieval_top_k=10, rerank_top_k=6, max_context_tokens=4000, chat_model="mock"
        ),
    )


async def run_pipeline(deps: GraphDependencies, query: str, *, role: RoleType = RoleType.STUDENT):
    """Walk nodes in builder order, honoring routing. Returns the AnswerResult."""
    n = GraphNodes(deps)
    state = initial_state(
        query=query,
        role=role,
        user_id=None,
        session_id=None,
        language_override=None,
        correlation_id=None,
        trace_id=None,
    )

    async def _abstain():  # type: ignore[no-untyped-def]
        state.update(await n.abstain(state))
        state.update(await n.memory_update(state))
        return state["result"]

    state.update(await n.input_node(state))
    if n.route_after_input(state) == "abstain":
        return await _abstain()
    state.update(await n.language_detection(state))
    state.update(await n.query_processing(state))
    # RC3: pre-retrieval injection screening can divert to abstain (mirrors builder.py).
    if n.route_after_query_processing(state) == "abstain":
        return await _abstain()
    state.update(await n.retrieval(state))
    state.update(await n.reranking(state))
    state.update(await n.grounding_validation(state))
    if n.route_after_grounding(state) == "abstain":
        return await _abstain()
    state.update(await n.prompt_building(state))
    state.update(await n.llm_generation(state))
    state.update(await n.response_validation(state))
    if n.route_after_validation(state) == "abstain":
        return await _abstain()
    state.update(await n.citation_generation(state))
    state.update(await n.confidence_calculation(state))
    if n.route_after_confidence(state) == "abstain":
        return await _abstain()
    state.update(await n.output_answer(state))
    state.update(await n.memory_update(state))
    return state["result"]


@pytest.fixture
def grounded_chunks() -> list[RetrievedChunk]:
    return [
        make_chunk(
            "The Skills4Future program orientation provides a grounded answer based on the "
            "provided context and program enrollment details."
        )
    ]
