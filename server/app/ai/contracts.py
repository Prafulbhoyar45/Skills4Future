"""AI shared contracts / value objects (AICD §7).

Provider-independent, immutable value objects passed between AI components and returned
by the orchestrator. ``AnswerResult`` carries the full provenance required by the frozen
invariants: citations + KB version + prompt version + confidence + outcome + trace id —
so every answer is reconstructable (EDD §10, AICD §12).

Abstention is a first-class successful outcome — never an error.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from enum import Enum

from app.infrastructure.persistence.enums import AnswerOutcome, RoleType


@dataclass(frozen=True)
class RetrievalFilter:
    """Role/language/date/version pre-filter applied BEFORE ANN (EDD §5, FR-2.9).

    This is the security-critical filter: unauthorized/expired/wrong-language chunks
    never enter similarity ranking.
    """

    role: RoleType
    language: str | None = None
    kb_version_id: uuid.UUID | None = None
    as_of: str | None = None  # ISO timestamp for effective/expiry window


@dataclass(frozen=True)
class RetrievedChunk:
    """A candidate chunk with its score + provenance."""

    chunk_id: uuid.UUID
    document_id: uuid.UUID
    kb_version_id: uuid.UUID
    content: str
    score: float
    language: str | None = None
    rank: int | None = None


@dataclass(frozen=True)
class Usage:
    """Token usage for a provider call (cost/telemetry)."""

    tokens_in: int = 0
    tokens_out: int = 0


@dataclass(frozen=True)
class Completion:
    """A provider generation result (provider-independent)."""

    text: str
    usage: Usage = field(default_factory=Usage)
    model: str | None = None
    provider: str | None = None
    finish_reason: str | None = None


@dataclass(frozen=True)
class Citation:
    """A verifiable citation binding an answer claim to a source chunk + KB version."""

    chunk_id: uuid.UUID
    document_id: uuid.UUID
    kb_version_id: uuid.UUID
    rank: int | None = None


class AbstentionReason(str, Enum):
    NO_CONTEXT = "no_context"                 # grounding gate: nothing relevant retrieved
    LOW_GROUNDING = "low_grounding"           # below relevance threshold
    UNFAITHFUL = "unfaithful"                 # hallucination guard blocked
    LOW_CONFIDENCE = "low_confidence"         # confidence below abstention threshold
    OUT_OF_SCOPE = "out_of_scope"             # refusal (advice/off-topic)
    UNSAFE = "unsafe"                         # moderation/injection block
    PROVIDER_UNAVAILABLE = "provider_unavailable"


@dataclass(frozen=True)
class AnswerRequest:
    """Input to the AI orchestrator (AICD §7)."""

    query: str
    role: RoleType
    user_id: uuid.UUID | None = None
    session_id: uuid.UUID | None = None
    language: str | None = None               # override; else auto-detected


@dataclass(frozen=True)
class AnswerResult:
    """Output of the AI orchestrator — carries full provenance (AICD §7/§12).

    ``outcome`` is ANSWERED or ABSTAINED/REFUSED. On abstention, ``answer`` holds the safe
    no-answer message and ``abstention_reason`` explains why; citations are empty.
    """

    outcome: AnswerOutcome
    answer: str
    language: str
    confidence: float
    citations: list[Citation] = field(default_factory=list)
    kb_version_id: uuid.UUID | None = None
    prompt_version: str | None = None
    model: str | None = None
    provider: str | None = None
    trace_id: str | None = None
    abstention_reason: AbstentionReason | None = None
    usage: Usage = field(default_factory=Usage)

    @property
    def is_answered(self) -> bool:
        return self.outcome is AnswerOutcome.ANSWERED
