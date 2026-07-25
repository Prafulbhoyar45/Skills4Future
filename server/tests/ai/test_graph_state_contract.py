"""GraphState must declare every key the routes read.

Latent defect found 2026-07-24 while validating the outage fix. `_validation_pass` and
`_answerable` were written by nodes and read by routes, but never declared in
`GraphState`. LangGraph coerces the state handed to a callable annotated
``state: GraphState`` down to that schema, so both routes read `None` and took their
`abstain` branch unconditionally — the graph could NEVER reach `output_answer`.

Every query abstained even with perfect retrieval and a correct, fully-grounded draft
answer. The provider outage masked it: while embeddings were dead, every query already
abstained upstream, so no healthy query ever exercised the routing.

Two layers of cover here, because either alone would have missed it:
  1. a schema contract test (cheap, no LangGraph), and
  2. a behavioural test proving an annotated callable really does lose undeclared keys.
"""

from __future__ import annotations

import inspect
from typing import TypedDict

import pytest

from app.ai.graph.state import GraphState

# Keys written by nodes purely to steer routing.
ROUTING_KEYS = ("_validation_pass", "_answerable")


class _ProbeState(TypedDict, total=False):
    """Module-level so LangGraph can resolve the annotation (it uses get_type_hints)."""

    declared: str


@pytest.mark.parametrize("key", ROUTING_KEYS)
def test_routing_keys_are_declared_in_graph_state(key):
    """If this fails, the graph silently abstains on every query."""
    assert key in GraphState.__annotations__, (
        f"'{key}' is read by a route but not declared in GraphState. LangGraph strips "
        f"undeclared keys from state passed to callables annotated `state: GraphState`, "
        f"so the route will read None and always abstain."
    )


def test_every_state_key_read_by_a_route_is_declared():
    """Catches the same class of defect for routes added later."""
    from app.ai.graph import nodes as nodes_module

    declared = set(GraphState.__annotations__)
    missing: list[tuple[str, str]] = []

    for name in dir(nodes_module.GraphNodes):
        if not name.startswith("route_after_"):
            continue
        source = inspect.getsource(getattr(nodes_module.GraphNodes, name))
        for key in _state_keys_in(source):
            if key not in declared:
                missing.append((name, key))

    assert missing == [], f"routes read undeclared GraphState keys: {missing}"


def _state_keys_in(source: str) -> set[str]:
    import re

    return set(re.findall(r"state\.get\(\s*[\"']([^\"']+)[\"']", source))


async def test_langgraph_strips_undeclared_keys_from_annotated_callables():
    """Pins the LangGraph behaviour this contract depends on.

    If a future LangGraph version stops filtering, this test fails and tells us the
    contract test above is no longer load-bearing — rather than leaving us guessing.
    """
    from langgraph.graph import END, START, StateGraph

    seen: dict[str, object] = {}

    async def node(state: _ProbeState) -> _ProbeState:
        return {"declared": "x", "_undeclared": True}  # type: ignore[typeddict-unknown-key]

    def annotated_route(state: _ProbeState) -> str:
        seen["annotated"] = state.get("_undeclared")
        return "end"

    def plain_route(state) -> str:
        seen["plain"] = state.get("_undeclared")
        return "end"

    for _label, route in (("annotated", annotated_route), ("plain", plain_route)):
        graph = StateGraph(_ProbeState)
        graph.add_node("n", node)
        graph.add_conditional_edges("n", route, {"end": END})
        graph.add_edge(START, "n")
        await graph.compile().ainvoke({})

    assert seen["annotated"] is None, "annotated callable unexpectedly saw an undeclared key"
    assert seen["plain"] is True, "plain callable should receive the raw state"
