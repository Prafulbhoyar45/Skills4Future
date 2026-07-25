"""Graph dependency container (LLD §12 DI).

Bundles all AI components a request needs. Built per request (session-scoped retrieval)
by the orchestrator and injected into the node closures. Provider-independent and
fully configurable from settings.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.ai.citations import CitationGenerator, CitationResolver
from app.ai.confidence import ConfidenceCalculator, ThresholdModel
from app.ai.guardrails import (
    GroundingGate,
    HallucinationGuard,
    InputValidator,
    PolicyEngine,
    PromptInjectionDetector,
    ResponseValidator,
)
from app.ai.language import LanguageRouter
from app.ai.prompting import PromptManager
from app.ai.providers import ProviderRouter
from app.ai.reranking import HeuristicReranker
from app.ai.retrieval import VectorRetriever
from app.ai.telemetry import AIMetrics
from app.ai.tokenization import Tokenizer


@dataclass
class GraphConfig:
    retrieval_top_k: int
    rerank_top_k: int
    max_context_tokens: int
    chat_model: str
    prompt_name: str = "system.grounding"
    prompt_version: str = "1.2.0"
    # RC3: enforce prompt-injection screening BEFORE retrieval. Configurable so an operator can
    # disable enforcement without a code change (S4F_AI_INJECTION_ENFORCE=false).
    injection_enforcement_enabled: bool = True


@dataclass
class GraphDependencies:
    retriever: VectorRetriever
    reranker: HeuristicReranker
    grounding_gate: GroundingGate
    prompt_manager: PromptManager
    provider_router: ProviderRouter
    hallucination_guard: HallucinationGuard
    response_validator: ResponseValidator
    input_validator: InputValidator
    policy_engine: PolicyEngine
    citation_generator: CitationGenerator
    citation_resolver: CitationResolver
    confidence: ConfidenceCalculator
    threshold: ThresholdModel
    language_router: LanguageRouter
    tokenizer: Tokenizer
    metrics: AIMetrics
    config: GraphConfig
    # RC3 runtime security enforcement. Optional so every existing construction site (and test)
    # keeps working unchanged; when absent the node builds the default detector.
    injection_detector: PromptInjectionDetector | None = None
