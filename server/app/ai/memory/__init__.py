"""Conversation memory (LLD §6, §13.7).

Short-term windowed history + a summary slot. Strictly session/user-scoped (no
cross-user leakage). Summarization is a PLACEHOLDER (no summarization model in this phase);
the windowed history + persisted summary slot are provided, and a model-backed summarizer
drops in behind the same interface later.

Persistence integrates with the ``ConversationMemory`` entity (Phase 2.2) via the caller's
session — this module builds the context; the graph's Memory Update node persists it.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Turn:
    role: str          # "user" | "assistant"
    content: str


@dataclass
class ConversationContext:
    """The memory a turn is answered against."""

    summary: str = ""
    recent_turns: list[Turn] = field(default_factory=list)

    def as_prompt_summary(self, *, max_chars: int = 1200) -> str:
        recent = "\n".join(f"{t.role}: {t.content}" for t in self.recent_turns)
        combined = (self.summary + "\n" + recent).strip()
        return combined[:max_chars]


class HistoryBuilder:
    """Builds a windowed conversation context from persisted turns."""

    def __init__(self, *, window: int = 6) -> None:
        self._window = window

    def build(self, summary: str, turns: list[Turn]) -> ConversationContext:
        return ConversationContext(summary=summary, recent_turns=turns[-self._window :])


class SummarizationPlaceholder:
    """PLACEHOLDER — rolling summary via a model (no summarization model this phase)."""

    def summarize(self, context: ConversationContext) -> str:  # noqa: ARG002
        raise NotImplementedError("Summarization model is wired in a later phase")


class MemoryManager:
    """Owns per-session memory read/build (persistence handled by the graph's UoW)."""

    def __init__(self, *, window: int = 6) -> None:
        self._history = HistoryBuilder(window=window)

    def build_context(self, summary: str, turns: list[Turn]) -> ConversationContext:
        return self._history.build(summary, turns)


__all__ = [
    "Turn",
    "ConversationContext",
    "HistoryBuilder",
    "MemoryManager",
    "SummarizationPlaceholder",
]
