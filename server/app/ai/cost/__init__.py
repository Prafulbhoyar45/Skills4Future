"""Cost accounting & budget hooks (AIEO §3, SIDA §13).

Provider-independent token/cost accounting + budget hooks. Records per-call usage; a
pricing table converts tokens → cost. Budget hooks let a later phase enforce spend caps.
Persistence to ``ProviderUsage`` is done by the caller/UoW (this computes, does not commit).
"""

from __future__ import annotations

from dataclasses import dataclass

from app.ai.contracts import Usage
from app.infrastructure.persistence.enums import ProviderType


@dataclass(frozen=True)
class CostEstimate:
    tokens_in: int
    tokens_out: int
    cost: float
    currency: str = "USD"


# Illustrative per-1K-token prices (USD). Real prices are config/vendor-managed [TBC].
_PRICES: dict[ProviderType, tuple[float, float]] = {
    ProviderType.GEMINI: (0.0, 0.0),
    ProviderType.OPENAI: (0.0, 0.0),
    ProviderType.CLAUDE: (0.0, 0.0),
    ProviderType.OLLAMA: (0.0, 0.0),   # self-hosted → no per-token price
}


class TokenAccounting:
    def estimate(self, provider: ProviderType, usage: Usage) -> CostEstimate:
        price_in, price_out = _PRICES.get(provider, (0.0, 0.0))
        cost = (usage.tokens_in / 1000) * price_in + (usage.tokens_out / 1000) * price_out
        return CostEstimate(usage.tokens_in, usage.tokens_out, round(cost, 6))


class BudgetHook:
    """Budget guardrail seam (SIDA §13). Enforcement wired in a later phase."""

    def __init__(self, *, monthly_limit: float | None = None) -> None:
        self._limit = monthly_limit

    def is_within_budget(self, spent: float) -> bool:
        return self._limit is None or spent <= self._limit


__all__ = ["BudgetHook", "CostEstimate", "TokenAccounting"]
