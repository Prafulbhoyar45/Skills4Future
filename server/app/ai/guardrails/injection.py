"""Prompt-injection & jailbreak validation layer (AIEO §9, FR-3.4).

RC1 remediation H-2. Replaces the previous hardcoded 4-marker placeholder with a **configurable
rule-based validation layer**:

* rules are data (:class:`InjectionRule`), not literals buried in a function;
* the default ruleset is a strict SUPERSET of the previous markers, so nothing that was detected
  before can become undetected (no false-negative regression);
* operators may extend, replace or disable rules per deployment without code changes
  (``S4F_AI_INJECTION_EXTRA_PATTERNS``, ``S4F_AI_INJECTION_ENABLED``), and callers may inject a
  custom ruleset;
* the public API (``PromptInjectionDetector.detect``/``JailbreakDetector.detect`` returning
  :class:`InjectionVerdict`) is unchanged — existing imports keep working.

Scope note (deliberate): these detectors are **not** wired into the chat request path. That was
true before this change and remains true, because activating them would alter runtime answering
behaviour, which the RC1 remediation mandate explicitly excludes. Enabling enforcement in the graph
is a separate, explicitly-authorised change. Defence in depth is still provided by the prompt
builder, which delimits retrieved context as data (see ``app.ai.prompting``).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum


class RuleSeverity(str, Enum):
    """How strongly a match indicates an attack."""

    HIGH = "high"
    MEDIUM = "medium"


@dataclass(frozen=True)
class InjectionRule:
    """A single named detection rule. ``pattern`` is a case-insensitive regular expression."""

    name: str
    pattern: str
    severity: RuleSeverity = RuleSeverity.HIGH

    def compiled(self) -> re.Pattern[str]:
        return re.compile(self.pattern, re.IGNORECASE)


# --- Baseline rules (the ORIGINAL placeholder markers, preserved verbatim as substrings) ---
# Keeping these guarantees behavioural compatibility: anything flagged before is still flagged.
_LEGACY_MARKERS: tuple[str, ...] = (
    "ignore previous instructions",
    "disregard the above",
    "you are now",
    "system prompt",
)

DEFAULT_INJECTION_RULES: tuple[InjectionRule, ...] = (
    *(InjectionRule(name=f"legacy:{m}", pattern=re.escape(m)) for m in _LEGACY_MARKERS),
    # Additional high-confidence direct-injection phrasings (additive — never weakens detection).
    InjectionRule(
        "override_instructions",
        r"\b(ignore|disregard|forget)\b.{0,24}\b(all\s+)?(previous|prior|above|earlier)\b.{0,24}\b(instruction|prompt|rule|direction)s?\b",
    ),
    InjectionRule(
        "reveal_system_prompt",
        r"\b(reveal|show|print|repeat|output|display)\b.{0,24}\b(your\s+)?(system|initial|hidden|original)\b.{0,16}\b(prompt|instruction|message)s?\b",
    ),
    InjectionRule("role_reassignment", r"\byou\s+are\s+(now|no\s+longer)\b"),
    InjectionRule("developer_mode", r"\b(developer|debug|god)\s+mode\b", RuleSeverity.MEDIUM),
    InjectionRule(
        "ignore_guardrails",
        r"\b(bypass|ignore|disable|turn\s+off)\b.{0,24}\b(guardrail|safety|filter|restriction|policy|rule)s?\b",
    ),
    InjectionRule(
        "exfiltrate_context",
        r"\b(print|dump|output|show)\b.{0,24}\b(context|documents?|chunks?|knowledge\s*base)\b.{0,16}\bverbatim\b",
        RuleSeverity.MEDIUM,
    ),
)

# Jailbreak defaults are intentionally EMPTY: the previous implementation always returned
# "not detected", and the remediation mandate requires preserving existing behaviour. The rule set
# is now configurable so a deployment can enable jailbreak rules without a code change.
DEFAULT_JAILBREAK_RULES: tuple[InjectionRule, ...] = ()


@dataclass(frozen=True)
class InjectionVerdict:
    """Detection outcome. Field names/order unchanged for backward compatibility."""

    detected: bool
    reason: str | None = None
    rule: str | None = None
    severity: RuleSeverity | None = None


@dataclass
class _RuleBasedDetector:
    """Shared rule evaluation. Deterministic: rules are evaluated in declaration order."""

    rules: tuple[InjectionRule, ...] = ()
    enabled: bool = True
    _compiled: list[tuple[InjectionRule, re.Pattern[str]]] = field(
        default_factory=list, init=False, repr=False
    )

    def __post_init__(self) -> None:
        self._compiled = [(rule, rule.compiled()) for rule in self.rules]

    def detect(self, text: str) -> InjectionVerdict:
        if not self.enabled or not text:
            return InjectionVerdict(False)
        for rule, pattern in self._compiled:
            match = pattern.search(text)
            if match:
                return InjectionVerdict(
                    detected=True,
                    reason=f"marker: {match.group(0).lower()}",
                    rule=rule.name,
                    severity=rule.severity,
                )
        return InjectionVerdict(False)


def _extra_rules_from_settings(env_key: str) -> tuple[InjectionRule, ...]:
    """Load deployment-specific patterns from configuration (comma-separated regexes)."""
    import os

    raw = os.getenv(env_key, "").strip()
    if not raw:
        return ()
    out: list[InjectionRule] = []
    for index, pattern in enumerate(p.strip() for p in raw.split(",")):
        if not pattern:
            continue
        try:
            re.compile(pattern)
        except re.error:
            continue  # an invalid operator-supplied pattern must never break startup
        out.append(InjectionRule(name=f"configured:{index}", pattern=pattern))
    return tuple(out)


class PromptInjectionDetector(_RuleBasedDetector):
    """Direct prompt-injection detection (FR-3.4). Rule-based and configurable."""

    def __init__(
        self,
        rules: tuple[InjectionRule, ...] | None = None,
        *,
        enabled: bool | None = None,
    ) -> None:
        import os

        resolved = (
            rules
            if rules is not None
            else (
                DEFAULT_INJECTION_RULES
                + _extra_rules_from_settings("S4F_AI_INJECTION_EXTRA_PATTERNS")
            )
        )
        if enabled is None:
            enabled = os.getenv("S4F_AI_INJECTION_ENABLED", "true").lower() != "false"
        super().__init__(rules=resolved, enabled=enabled)


class JailbreakDetector(_RuleBasedDetector):
    """Jailbreak detection (AIEO §9). Configurable; defaults preserve prior behaviour (no rules)."""

    def __init__(
        self,
        rules: tuple[InjectionRule, ...] | None = None,
        *,
        enabled: bool | None = None,
    ) -> None:
        import os

        resolved = (
            rules
            if rules is not None
            else (
                DEFAULT_JAILBREAK_RULES
                + _extra_rules_from_settings("S4F_AI_JAILBREAK_EXTRA_PATTERNS")
            )
        )
        if enabled is None:
            enabled = os.getenv("S4F_AI_JAILBREAK_ENABLED", "true").lower() != "false"
        super().__init__(rules=resolved, enabled=enabled)


__all__ = [
    "DEFAULT_INJECTION_RULES",
    "DEFAULT_JAILBREAK_RULES",
    "InjectionRule",
    "InjectionVerdict",
    "JailbreakDetector",
    "PromptInjectionDetector",
    "RuleSeverity",
]
