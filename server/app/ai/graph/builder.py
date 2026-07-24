"""LangGraph assembly (LLD §6).

Builds and compiles the enterprise grounding graph exactly as approved (LLD §6 node set),
with the conditional edges that enforce grounded-or-abstain. This module imports LangGraph;
the node functions (nodes.py) do NOT, so nodes are unit-testable without the package.

Error/retry transitions: node-level failures are handled inside nodes (they route to
abstention — the safe terminal), and provider calls carry retries in the provider layer
(LLD §11). This keeps the graph deterministic and always terminating in a safe state.
"""

from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from app.ai.graph.deps import GraphDependencies
from app.ai.graph.nodes import GraphNodes
from app.ai.graph.state import GraphState


def build_graph(deps: GraphDependencies):  # type: ignore[no-untyped-def]
    """Construct + compile the LangGraph pipeline. Returns a compiled runnable."""
    n = GraphNodes(deps)
    g: StateGraph = StateGraph(GraphState)

    # Nodes (LLD §6 node set).
    g.add_node("input", n.input_node)
    g.add_node("language_detection", n.language_detection)
    g.add_node("query_processing", n.query_processing)
    g.add_node("retrieval", n.retrieval)
    g.add_node("reranking", n.reranking)
    g.add_node("grounding_validation", n.grounding_validation)
    g.add_node("prompt_building", n.prompt_building)
    g.add_node("llm_generation", n.llm_generation)
    g.add_node("response_validation", n.response_validation)
    g.add_node("citation_generation", n.citation_generation)
    g.add_node("confidence_calculation", n.confidence_calculation)
    g.add_node("output_answer", n.output_answer)
    g.add_node("abstain", n.abstain)
    g.add_node("memory_update", n.memory_update)

    # Edges.
    g.add_edge(START, "input")
    g.add_conditional_edges(
        "input",
        n.route_after_input,
        {"language_detection": "language_detection", "abstain": "abstain"},
    )
    g.add_edge("language_detection", "query_processing")
    # RC3 runtime security enforcement: pre-retrieval injection screening can divert to abstain,
    # so a blocked request never reaches the vector store.
    g.add_conditional_edges(
        "query_processing",
        n.route_after_query_processing,
        {"retrieval": "retrieval", "abstain": "abstain"},
    )
    g.add_edge("retrieval", "reranking")
    g.add_edge("reranking", "grounding_validation")
    g.add_conditional_edges(
        "grounding_validation",
        n.route_after_grounding,
        {"prompt_building": "prompt_building", "abstain": "abstain"},
    )
    g.add_edge("prompt_building", "llm_generation")
    g.add_edge("llm_generation", "response_validation")
    g.add_conditional_edges(
        "response_validation",
        n.route_after_validation,
        {"citation_generation": "citation_generation", "abstain": "abstain"},
    )
    g.add_edge("citation_generation", "confidence_calculation")
    g.add_conditional_edges(
        "confidence_calculation",
        n.route_after_confidence,
        {"output_answer": "output_answer", "abstain": "abstain"},
    )
    g.add_edge("output_answer", "memory_update")
    g.add_edge("abstain", "memory_update")
    g.add_edge("memory_update", END)

    return g.compile()
