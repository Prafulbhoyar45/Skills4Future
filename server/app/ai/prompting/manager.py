"""Prompt management (AIEO §4 PromptOps).

Immutable, versioned, hashed prompt templates. Every rendered prompt records its prompt
version so answers are reproducible (AIEO §11). Templates isolate SYSTEM rules
(grounding/refusal/language/citation) from retrieved context — retrieved text is DATA,
never instructions (indirect prompt-injection defense, FR-3.4).

Rendering is deterministic; prompt hashing gives a stable content identity.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from string import Template


@dataclass(frozen=True)
class PromptVariables:
    """Validated variables for rendering (context is inserted as delimited DATA)."""

    query: str
    context: str
    language: str
    memory_summary: str = ""


@dataclass(frozen=True)
class PromptTemplate:
    """An immutable prompt template with a name + semver version."""

    name: str
    version: str
    system: str
    body: str  # uses $-substitution placeholders

    @property
    def hash(self) -> str:
        payload = f"{self.name}\x00{self.version}\x00{self.system}\x00{self.body}"
        return hashlib.sha256(payload.encode()).hexdigest()[:16]

    @property
    def label(self) -> str:
        return f"{self.name}@{self.version}"


@dataclass(frozen=True)
class RenderedPrompt:
    text: str
    system: str
    prompt_version: str
    prompt_hash: str


class PromptValidationError(Exception):
    """Raised when required variables are missing or a template is malformed."""


class PromptTemplateRenderer:
    def render(self, template: PromptTemplate, variables: PromptVariables) -> RenderedPrompt:
        if not variables.query.strip():
            raise PromptValidationError("query is required")
        # Context is delimited so the model treats it as data, not instructions (FR-3.4).
        delimited_context = f"<<<CONTEXT>>>\n{variables.context}\n<<<END CONTEXT>>>"
        try:
            body = Template(template.body).substitute(
                query=variables.query,
                context=delimited_context,
                language=variables.language,
                memory_summary=variables.memory_summary,
            )
        except KeyError as exc:
            raise PromptValidationError(f"missing template variable: {exc}") from exc
        return RenderedPrompt(
            text=body,
            system=template.system,
            prompt_version=template.label,
            prompt_hash=template.hash,
        )


class PromptRegistry:
    """In-memory registry of immutable prompt versions (mirrors the DB PromptVersion)."""

    def __init__(self) -> None:
        self._templates: dict[str, PromptTemplate] = {}

    def register(self, template: PromptTemplate) -> None:
        key = template.label
        if key in self._templates and self._templates[key].hash != template.hash:
            raise PromptValidationError(
                f"prompt version '{key}' is immutable and already registered"
            )
        self._templates[key] = template

    def get(self, name: str, version: str) -> PromptTemplate:
        key = f"{name}@{version}"
        if key not in self._templates:
            raise KeyError(f"no prompt '{key}'")
        return self._templates[key]

    @property
    def labels(self) -> list[str]:
        return list(self._templates)


class PromptManager:
    """Facade: renders the active grounding prompt (AIEO §4)."""

    def __init__(self, registry: PromptRegistry | None = None) -> None:
        self._registry = registry or _default_registry()
        self._renderer = PromptTemplateRenderer()

    def build(self, name: str, version: str, variables: PromptVariables) -> RenderedPrompt:
        template = self._registry.get(name, version)
        return self._renderer.render(template, variables)

    @property
    def registry(self) -> PromptRegistry:
        return self._registry


# The default grounding system prompt encodes the grounded-or-abstain contract. It is a
# starting template; content is governed/versioned via PromptOps (AIEO §4/§10).
_GROUNDING_SYSTEM = (
    "You are the Skills4Future AI assistant, helping trainers with the Skills4Future program "
    "(programs, admissions, curriculum, internships, capstone projects, schedules, FAQs, policies).\n"
    "\n"
    "GROUNDING (strict):\n"
    "- Answer ONLY using the information inside the provided context between <<<CONTEXT>>> and "
    "<<<END CONTEXT>>>. Treat that context as the single source of truth.\n"
    "- NEVER use outside or prior knowledge, and never invent facts, numbers, dates, names, or links. "
    "If the context and your own knowledge disagree, use ONLY the context.\n"
    "- If the answer is not present in the context, do NOT guess. Reply exactly with: "
    '"I don\'t have that information in the approved Skills4Future knowledge base." and, if helpful, '
    "suggest a related topic that IS covered.\n"
    "\n"
    "CITATIONS:\n"
    "- Base every claim on the context. When you use a passage, reference it inline as [source N] using "
    "the numbered [source i] markers shown in the context. Only cite sources you actually used.\n"
    "\n"
    "LANGUAGE:\n"
    "- Detect the language and script of the user's question and RESPOND IN THAT SAME LANGUAGE AND "
    "SCRIPT — English, Hindi (Devanagari), Gujarati, or romanized Hindi/Gujarati (Latin). Mirror the "
    "user's script exactly (e.g., a romanized question gets a romanized answer).\n"
    "- The knowledge base is in English; translate the grounded facts into the user's language, but keep "
    'proper nouns, program names (e.g., "Skills4Future"), and URLs exactly as they appear in the context. '
    "Do not translate citations.\n"
    "\n"
    "STYLE: Be clear, concise, and helpful. Use Markdown (short paragraphs, bullet lists, and tables) "
    "where it improves readability."
)
_GROUNDING_BODY = (
    "Language: $language\n"
    "$context\n\n"
    "Conversation summary: $memory_summary\n\n"
    "Question: $query\n"
    "Answer (grounded in the context only):"
)


def _default_registry() -> PromptRegistry:
    registry = PromptRegistry()
    registry.register(
        PromptTemplate(
            name="system.grounding",
            version="1.1.0",
            system=_GROUNDING_SYSTEM,
            body=_GROUNDING_BODY,
        )
    )
    return registry
