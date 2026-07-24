"""LangGraph node functions (LLD §6).

Each node is an async function over :class:`GraphState`, closed over the injected
:class:`GraphDependencies`. Nodes return partial state updates. Routing functions drive
the conditional edges that enforce **grounded-or-abstain**:

    grounding_validation ─▶ prompt_building | abstain
    response_validation  ─▶ citation_generation | abstain
    confidence_calculation ─▶ output_answer | abstain

Three independent gates can route to abstention — the pipeline structurally cannot emit an
ungrounded, unfaithful, or low-confidence answer.
"""

from __future__ import annotations

from app.ai.confidence import ConfidenceSignals
from app.ai.contracts import (
    AbstentionReason,
    AnswerResult,
    RetrievalFilter,
)
from app.ai.graph.deps import GraphDependencies
from app.ai.graph.state import GraphState
from app.ai.guardrails import PromptInjectionDetector, ValidationVerdict, build_abstention
from app.ai.prompting import PromptVariables
from app.ai.providers import GenerationParams, ProviderUnavailableError
from app.infrastructure.persistence.enums import AnswerOutcome
from app.logging import LogChannel, get_logger

_log = get_logger(LogChannel.AI)

# Phrases the grounding prompt instructs the model to emit when the answer is NOT in the
# context. Detecting the model's own refusal lets us surface a clean abstention (outcome=
# abstained) instead of a low-value "answer". This recognizes a refusal — it never fabricates.
_REFUSAL_MARKERS = (
    "don't have that information",
    "do not have that information",
    "not in the approved",
    "isn't in the approved",
    "is not in the approved",
    "not covered by the",
)


def _is_grounded_refusal(text: str) -> bool:
    low = " ".join(text.lower().split())
    # Only treat SHORT answers as refusals (a long answer that mentions "don't have X" detail
    # is still a real answer). The canonical refusal is a single short sentence.
    if len(low) > 320:
        return False
    return any(marker in low for marker in _REFUSAL_MARKERS)


class GraphNodes:
    def __init__(self, deps: GraphDependencies) -> None:
        self.d = deps

    # ---------- nodes ----------
    async def input_node(self, state: GraphState) -> GraphState:
        query = state["query"]
        verdict = self.d.input_validator.validate(query)
        if verdict.verdict is ValidationVerdict.REFUSE:
            return {"abstention_reason": AbstentionReason.UNSAFE}
        if self.d.policy_engine.is_out_of_scope(query):
            return {"abstention_reason": AbstentionReason.OUT_OF_SCOPE}
        return {}

    async def language_detection(self, state: GraphState) -> GraphState:
        language = self.d.language_router.route(
            state["query"], override=state.get("language_override")
        )
        return {"language": language}

    async def query_processing(self, state: GraphState) -> GraphState:
        # Foundation: pass-through (reference resolution/condensation is a later enhancement).
        processed: GraphState = {"processed_query": state["query"]}

        # --- RC3 runtime security enforcement: screen BEFORE retrieval -------------------------
        # Blocking here (rather than after retrieval) means an injection attempt never reaches the
        # vector store and no knowledge-base context is assembled for it. On detection the request
        # follows the EXISTING abstention path — grounded-or-abstain is preserved and no answer is
        # fabricated. Disable with GraphConfig.injection_enforcement_enabled = False.
        if not getattr(self.d.config, "injection_enforcement_enabled", True):
            return processed
        detector = self.d.injection_detector or PromptInjectionDetector()
        verdict = detector.detect(state["query"])
        if verdict.detected:
            # Audit trail: rule + severity, never the raw user text (avoids logging PII/payloads).
            _log.warning(
                "ai.security.injection_blocked",
                extra={
                    "event": "ai.security.injection_blocked",
                    "rule": verdict.rule,
                    "severity": verdict.severity.value if verdict.severity else None,
                    "stage": "pre_retrieval",
                    "action": "abstain",
                },
            )
            # The abstain node records the abstention metric via the existing AIMetrics API.
            return {
                **processed,
                "candidates": [],
                "abstention_reason": AbstentionReason.UNSAFE,
            }
        return processed

    async def retrieval(self, state: GraphState) -> GraphState:
        # The approved KB is English (single-language corpus). The query embedding model is
        # multilingual, so a Hindi/Gujarati/romanized query retrieves the English content
        # cross-lingually. We therefore DO NOT pre-filter by the query's detected language
        # (that would exclude the English KB and force an abstention); the response language
        # is handled by the prompt. Role + KB-version pre-filters are preserved.
        flt = RetrievalFilter(
            role=state["role"],
            # cross-language retrieval over the English KB (EDD §15 upstream fallback)
            language=None,
            kb_version_id=state.get("kb_version_id"),
        )
        try:
            candidates = await self.d.retriever.retrieve(
                state["processed_query"], flt, top_k=self.d.config.retrieval_top_k
            )
        except ProviderUnavailableError:
            return {"candidates": [], "abstention_reason": AbstentionReason.PROVIDER_UNAVAILABLE}
        except Exception:
            _log.error("ai.retrieval.failed", extra={"event": "ai.retrieval.failed"})
            return {"candidates": [], "abstention_reason": AbstentionReason.NO_CONTEXT}
        # Debug instrumentation (retrieval diagnostics — no PII beyond the user's own query).
        _log.debug(
            "ai.retrieval.debug",
            extra={
                "event": "ai.retrieval.debug",
                "language": state.get("language"),
                "top_k": self.d.config.retrieval_top_k,
                "candidates": len(candidates),
                "top_score": round(candidates[0].score, 4) if candidates else 0.0,
            },
        )
        return {"candidates": candidates}

    async def reranking(self, state: GraphState) -> GraphState:
        reranked = await self.d.reranker.rerank(
            state["processed_query"], state.get("candidates", []), top_k=self.d.config.rerank_top_k
        )
        return {"reranked": reranked}

    async def grounding_validation(self, state: GraphState) -> GraphState:
        decision = self.d.grounding_gate.evaluate(state.get("reranked", []))
        self.d.metrics.record_retrieval(
            candidates=len(state.get("reranked", [])), grounded=decision.passed
        )
        update: GraphState = {
            "grounding_passed": decision.passed,
            "grounding_top_score": decision.top_score,
        }
        if not decision.passed:
            update["abstention_reason"] = decision.reason
        return update

    async def prompt_building(self, state: GraphState) -> GraphState:
        chunks = state.get("reranked", [])
        context_text = self._build_context(chunks)
        rendered = self.d.prompt_manager.build(
            self.d.config.prompt_name,
            self.d.config.prompt_version,
            PromptVariables(
                query=state["query"],
                context=context_text,
                language=state.get("language", "en"),
            ),
        )
        kb_version_id = chunks[0].kb_version_id if chunks else None
        return {
            "context_text": context_text,
            "prompt": rendered.text,
            "system_prompt": rendered.system,
            "prompt_version": rendered.prompt_version,
            "kb_version_id": kb_version_id,
        }

    async def llm_generation(self, state: GraphState) -> GraphState:
        params = GenerationParams(model=self.d.config.chat_model, system=state.get("system_prompt"))
        try:
            completion = await self.d.provider_router.generate(state["prompt"], params)
        except ProviderUnavailableError:
            return {"draft_answer": "", "abstention_reason": AbstentionReason.PROVIDER_UNAVAILABLE}
        return {
            "draft_answer": completion.text,
            "usage": completion.usage,
            "provider": completion.provider,
            "model": completion.model,
        }

    async def response_validation(self, state: GraphState) -> GraphState:
        draft = state.get("draft_answer", "")
        chunks = state.get("reranked", [])
        if not draft.strip():
            return {
                "_validation_pass": False,
                "abstention_reason": AbstentionReason.PROVIDER_UNAVAILABLE,
            }
        # The model was instructed to reply with the canonical "no information" phrase when the
        # answer isn't in the context. Recognize its OWN grounded refusal and surface it as a
        # proper abstention (outcome=abstained), not a low-value "answer". Not a hardcoded answer.
        if _is_grounded_refusal(draft):
            return {"_validation_pass": False, "abstention_reason": AbstentionReason.NO_CONTEXT}
        faith = self.d.hallucination_guard.is_faithful(draft, chunks)
        support = faith.support
        # A cross-lingual grounded answer is faithful (script-aware guard) but has ~0 lexical
        # overlap; use the retrieval grounding score as the faithfulness proxy so confidence
        # reflects the validated grounding instead of collapsing. English answers are unaffected
        # (a genuinely unsupported English answer is faithful=False and never reaches this branch).
        if faith.faithful and support == 0.0:
            support = float(state.get("grounding_top_score", 0.0) or 0.0)
        verdict = self.d.response_validator.validate(draft, faithful=faith.faithful)
        update: GraphState = {
            "faithfulness_support": support,
            "_validation_pass": verdict.verdict is ValidationVerdict.PASS,
        }  # type: ignore[typeddict-unknown-key]
        if verdict.verdict is not ValidationVerdict.PASS:
            update["abstention_reason"] = AbstentionReason.UNFAITHFUL
        return update

    async def citation_generation(self, state: GraphState) -> GraphState:
        chunks = state.get("reranked", [])
        citations = self.d.citation_generator.generate(state["draft_answer"], chunks)
        # Verify no fabricated citations (must reference provided context).
        if not self.d.citation_resolver.verify(citations, chunks):
            citations = []
        return {"citations": citations}

    async def confidence_calculation(self, state: GraphState) -> GraphState:
        rerank_top = max((c.score for c in state.get("reranked", [])), default=0.0)
        signals = ConfidenceSignals(
            grounding_top_score=state.get("grounding_top_score", 0.0),
            rerank_top_score=rerank_top,
            faithfulness_support=state.get("faithfulness_support", 0.0),
            citation_count=len(state.get("citations", [])),
        )
        confidence = self.d.confidence.score(signals)
        answerable = (
            not self.d.threshold.should_abstain(confidence)
            and len(state.get("citations", [])) > 0  # citation-required invariant
        )
        update: GraphState = {"confidence": confidence, "_answerable": answerable}  # type: ignore[typeddict-unknown-key]
        if not answerable:
            update["abstention_reason"] = AbstentionReason.LOW_CONFIDENCE
        return update

    async def output_answer(self, state: GraphState) -> GraphState:
        result = AnswerResult(
            outcome=AnswerOutcome.ANSWERED,
            answer=state["draft_answer"],
            language=state.get("language", "en"),
            confidence=state.get("confidence", 0.0),
            citations=state.get("citations", []),
            kb_version_id=state.get("kb_version_id"),
            prompt_version=state.get("prompt_version"),
            model=state.get("model"),
            provider=state.get("provider"),
            trace_id=state.get("trace_id"),
            usage=state.get("usage")
            or AnswerResult(  # type: ignore[arg-type]
                outcome=AnswerOutcome.ANSWERED, answer="", language="en", confidence=0.0
            ).usage,
        )
        return {"result": result}

    async def abstain(self, state: GraphState) -> GraphState:
        reason = state.get("abstention_reason") or AbstentionReason.NO_CONTEXT
        self.d.metrics.record_abstention(reason.value)
        result = build_abstention(
            reason,
            language=state.get("language", "en"),
            confidence=state.get("confidence", 0.0),
            trace_id=state.get("trace_id"),
            kb_version_id=state.get("kb_version_id"),
        )
        return {"result": result}

    async def memory_update(self, state: GraphState) -> GraphState:
        # Non-blocking: memory persistence is performed by the orchestrator's UoW. Here we
        # only emit the turn metric (log-and-continue — never blocks the response).
        result: AnswerResult = state["result"]
        self.d.metrics.record_turn(
            outcome=result.outcome.value, confidence=result.confidence, latency_ms=0.0
        )
        return {}

    # ---------- routing ----------
    def route_after_input(self, state: GraphState) -> str:
        return "abstain" if state.get("abstention_reason") else "language_detection"

    def route_after_query_processing(self, state: GraphState) -> str:
        """RC3: divert to abstain when pre-retrieval screening blocked the request."""
        return "abstain" if state.get("abstention_reason") else "retrieval"

    def route_after_grounding(self, state: GraphState) -> str:
        return "prompt_building" if state.get("grounding_passed") else "abstain"

    def route_after_validation(self, state: GraphState) -> str:
        return "citation_generation" if state.get("_validation_pass") else "abstain"  # type: ignore[return-value]

    def route_after_confidence(self, state: GraphState) -> str:
        return "output_answer" if state.get("_answerable") else "abstain"  # type: ignore[return-value]

    # ---------- helpers ----------
    def _build_context(self, chunks) -> str:  # type: ignore[no-untyped-def]
        parts = [f"[source {i}] {c.content}" for i, c in enumerate(chunks)]
        text = "\n\n".join(parts)
        return self.d.tokenizer.truncate_to_budget(text, budget=self.d.config.max_context_tokens)
