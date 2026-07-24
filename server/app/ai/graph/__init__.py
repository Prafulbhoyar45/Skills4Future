"""LangGraph foundation (LLD §6). Nodes + state are importable without LangGraph;
``build_graph`` (builder.py) imports LangGraph for assembly."""

from app.ai.graph.deps import GraphConfig, GraphDependencies
from app.ai.graph.nodes import GraphNodes
from app.ai.graph.state import GraphState, initial_state

__all__ = ["GraphState", "initial_state", "GraphNodes", "GraphDependencies", "GraphConfig"]
