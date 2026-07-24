"""Administration DTOs (AICD §4.6–§4.10, §11). Read-only status/metadata; no infra mutation."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

_STRICT = ConfigDict(extra="forbid")


class ProviderStatusSchema(BaseModel):
    model_config = _STRICT
    provider: str
    healthy: bool
    detail: str | None = None


class ProviderStatusListSchema(BaseModel):
    model_config = _STRICT
    active_provider: str
    fallbacks: list[str]
    providers: list[ProviderStatusSchema]


class FeatureFlagSchema(BaseModel):
    model_config = _STRICT
    flag: str
    enabled: bool


class ConfigMetadataSchema(BaseModel):
    model_config = _STRICT
    environment: str
    api_version: str
    llm_provider: str
    embedding_provider: str
    supported_formats: list[str]


class EvaluationStatusSchema(BaseModel):
    model_config = _STRICT
    golden_cases: int
    regression_cases: int
    note: str


class MetricsSummarySchema(BaseModel):
    model_config = _STRICT
    counters: dict[str, float]
    histograms: dict[str, dict]
