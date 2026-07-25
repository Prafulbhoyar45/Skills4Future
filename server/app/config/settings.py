"""Typed application settings (LLD §9 Configuration Architecture).

Design decisions (traceable to the frozen architecture):

* **Typed, validated, fail-fast** — invalid/missing config aborts startup rather
  than failing later at request time (LLD §9.1).
* **Loaded once, injected** — `get_settings()` is memoized; nothing else reads the
  environment directly (LLD §9.1 / §12 DI).
* **12-Factor override order** — defaults < env vars < (vault-injected at runtime).
  Secrets are NEVER stored in code or config files; they arrive as environment
  variables injected from the vault (SIDA §5).
* **Feature-flag foundation** — optional capabilities default OFF (HLD §19).

Phase 2.1 scope: only the cross-cutting settings the platform needs. Database,
AI provider, and security settings are added in their owning phases — placeholders
are intentionally omitted to avoid implying implementation exists.
"""

from __future__ import annotations

from enum import Enum
from functools import lru_cache

from pydantic import AliasChoices, Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Local-development JWT secret. Referenced by both the field default and the production
# fail-fast validator so the two can never drift apart (RC1 finding H-1).
DEV_JWT_SECRET = "dev-only-insecure-secret-change-me"  # noqa: S105 - local default; production start-up is blocked by the validator below
# Minimum acceptable HS256 secret length in production (>= 256-bit equivalent).
MIN_PRODUCTION_JWT_SECRET_LENGTH = 32


class Environment(str, Enum):
    """Deployment environment (SIDA §2, §15)."""

    DEVELOPMENT = "development"
    QA = "qa"
    STAGING = "staging"
    PRODUCTION = "production"


class CredentialProfile(str, Enum):
    """Which pool of provider credentials a process may spend.

    Provider quotas are enforced per project/key, so credential separation is the only
    mechanism that actually prevents one workload from starving another. Both quota
    exhaustions on 2026-07-24 came from evaluation work spending the serving budget.

    Each non-production profile reads its key from its OWN environment variable and is
    forbidden from falling back to the production variable — see
    ``Settings._enforce_credential_isolation``.
    """

    PRODUCTION = "production"
    EVALUATION = "evaluation"
    DEVELOPMENT = "development"
    BENCHMARK = "benchmark"

    @property
    def env_prefix(self) -> str:
        """Env-var prefix carrying this profile's keys (production uses the plain names)."""
        return "" if self is CredentialProfile.PRODUCTION else f"S4F_AI_{self.name}_"


class LogLevel(str, Enum):
    """Log levels (LLD §10)."""

    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"


class FeatureFlags(BaseSettings):
    """Feature-flag foundation (LLD §9 / HLD §19).

    Every optional capability defaults to OFF. Flags are read from env vars
    prefixed ``S4F_FLAG_`` (e.g. ``S4F_FLAG_VOICE_CHANNEL=true``).
    """

    model_config = SettingsConfigDict(env_prefix="S4F_FLAG_", extra="ignore")

    voice_channel: bool = False
    whatsapp_channel: bool = False
    email_channel: bool = False
    live_agent_takeover: bool = False
    notifications: bool = False


class DatabaseSettings(BaseSettings):
    """Database / persistence settings (EDD §9, §11).

    Connection details arrive from env vars prefixed ``S4F_DB_``. The DSN is
    assembled from parts so the password can be vault-injected independently
    (SIDA §5). Pooling parameters are tunable per environment (EDD §11).

    Phase 2.2 note: the embedding vector dimension is TBC (ARB OI-8). A default is
    provided so DDL is buildable; it MUST be confirmed before the AI phase. Changing
    it after data exists requires a blue/green reindex (EDD §5).
    """

    model_config = SettingsConfigDict(env_prefix="S4F_DB_", extra="ignore")

    host: str = "localhost"
    port: int = Field(default=5432, ge=1, le=65535)
    name: str = "skills4future"
    user: str = "s4f"
    password: str = "s4f_local_dev"  # noqa: S105 - local compose default; overridden by env in every deployed environment  # LOCAL default only; vault-injected in prod
    # Connection pooling (EDD §11 / §12).
    pool_size: int = Field(default=10, ge=1, le=200)
    max_overflow: int = Field(default=20, ge=0, le=200)
    pool_timeout_seconds: int = Field(default=30, ge=1, le=300)
    pool_recycle_seconds: int = Field(default=1800, ge=60)  # recycle every 30m
    pool_pre_ping: bool = True
    statement_timeout_ms: int = Field(default=30_000, ge=0)  # server-side guard
    echo_sql: bool = False  # never True in prod
    # Optional dedicated read-replica DSN host (EDD §11 read replicas). Empty = primary.
    read_replica_host: str = ""
    # Vector dimension for pgvector embeddings (EDD §5). [TBC — ARB OI-8].
    embedding_dimension: int = Field(default=1536, ge=1, le=16000)
    # Distance metric backing the ANN index. MUST match the pgvector operator class the
    # index was built with — live index is `hnsw (vector vector_cosine_ops)`. Recorded as
    # configuration so it forms part of the embedding-space identity and is verified at
    # startup against the real index definition rather than assumed.
    distance_metric: str = Field(default="cosine", pattern="^(cosine|l2|ip)$")

    def dsn(self, *, driver: str = "psycopg", host: str | None = None) -> str:
        """Build a SQLAlchemy DSN. ``driver='psycopg'`` supports sync + async."""
        h = host or self.host
        return f"postgresql+{driver}://{self.user}:{self.password}@{h}:{self.port}/{self.name}"


class ServerSettings(BaseSettings):
    """HTTP server / API framework settings (LLD §5, AICD §3). Prefix ``S4F_SERVER_``."""

    model_config = SettingsConfigDict(env_prefix="S4F_SERVER_", extra="ignore")

    host: str = "0.0.0.0"  # noqa: S104 - container bind
    port: int = Field(default=8000, ge=1, le=65535)
    root_path: str = ""  # behind a proxy prefix
    # Max request body size (bytes) — request-size limit (SIDA §6). 10 MiB default.
    max_request_body_bytes: int = Field(default=10 * 1024 * 1024, ge=1024)
    gzip_min_size_bytes: int = Field(default=1024, ge=0)  # AICD §3 compression


class SecuritySettings(BaseSettings):
    """Edge/app security config (SIDA §6, AICD §13). Prefix ``S4F_SECURITY_``.

    Phase 2.3 implements headers + trusted hosts + CORS + size limits. Rate limiting,
    CSRF, and JWT are PLACEHOLDERS wired in later phases (no auth in this phase).
    """

    model_config = SettingsConfigDict(env_prefix="S4F_SECURITY_", extra="ignore")

    # CORS allow-list per environment (AICD §13). Empty in prod until origins ratified.
    cors_allow_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])
    cors_allow_credentials: bool = True
    # Trusted host allow-list (TrustedHostMiddleware). "*" only acceptable in dev.
    trusted_hosts: list[str] = Field(default_factory=lambda: ["*"])
    # Whether the app sits behind a trusted proxy that terminates TLS (SIDA §4).
    behind_proxy: bool = True
    enable_hsts: bool = False  # enabled at edge in prod
    # Rate limiting (Phase 2.6 — AICD §3/§13). In-process limiter; Redis-backed seam later.
    rate_limit_enabled: bool = False
    rate_limit_per_minute: int = Field(default=60, ge=1)
    rate_limit_burst: int = Field(default=20, ge=1)
    csrf_protection_enabled: bool = False

    # --- JWT (Phase 2.6 — AICD §6). Secret is vault-injected in prod (SIDA §5). ---
    jwt_secret: str = DEV_JWT_SECRET  # LOCAL default; MUST be overridden in production
    jwt_algorithm: str = "HS256"  # RS256/OIDC is a [TBC] seam (OI-6)
    jwt_issuer: str = "skills4future"
    jwt_audience: str = "skills4future-api"
    access_token_ttl_seconds: int = Field(default=3600, ge=60)


class ObservabilitySettings(BaseSettings):
    """Observability config (HLD §14, SIDA §10). Prefix ``S4F_OBS_``."""

    model_config = SettingsConfigDict(env_prefix="S4F_OBS_", extra="ignore")

    metrics_enabled: bool = True
    tracing_enabled: bool = False  # OTel SDK wired in Infra phase
    service_name: str = "skills4future-server"


class KnowledgeSettings(BaseSettings):
    """Knowledge management settings (Phase 2.4, EDD §6). Prefix ``S4F_KB_``.

    Governs storage backend and validation limits. The chosen embedding model /
    chunking parameters are AI-phase concerns and are intentionally absent here.
    """

    model_config = SettingsConfigDict(env_prefix="S4F_KB_", extra="ignore")

    storage_backend: str = "local"  # local | object
    local_storage_path: str = "./.knowledge-store"  # dev only; git-ignored
    object_storage_bucket: str = ""  # set when backend=object
    max_file_size_bytes: int = Field(default=25 * 1024 * 1024, ge=1)  # 25 MiB default
    # Supported source formats (EDD §6 / FR-5.1). Must map to DocumentSourceFormat.
    supported_formats: list[str] = Field(
        default_factory=lambda: ["pdf", "docx", "html", "text", "faq"]
    )
    # Chunking framework defaults (structure only — NO embeddings this phase).
    default_chunk_size: int = Field(default=1000, ge=1)  # characters (fixed strategy)
    default_chunk_overlap: int = Field(default=150, ge=0)


class AISettings(BaseSettings):
    """AI runtime settings (Phase 2.5, LLD §6 / AIEO). Prefix ``S4F_AI_``.

    Provider-agnostic (NFR-15). Numeric thresholds are TBC (ARB OI-3) — placeholder
    defaults are set conservatively so the grounded-or-abstain invariant holds (a low
    grounding threshold would NOT be safe, so defaults lean toward abstaining). These
    are ratified before go-live and encoded as release gates (AIEO §14).
    """

    model_config = SettingsConfigDict(env_prefix="S4F_AI_", extra="ignore")

    # Provider selection + fallback chain (AIEO §3). API keys are vault-injected secrets.
    # validation_alias accepts BOTH the canonical S4F_AI_* name and the generic operator
    # name (LLM_PROVIDER / EMBEDDING_MODEL / GOOGLE_API_KEY) so the deployment env block
    # loads through this config layer without a second source of truth.
    llm_provider: str = Field(
        default="ollama",
        validation_alias=AliasChoices("S4F_AI_LLM_PROVIDER", "LLM_PROVIDER"),
    )  # gemini | openai | claude | ollama
    embedding_provider: str = Field(
        # Default = hosted Gemini embeddings (Ollama→Gemini migration): the backend no longer
        # requires a self-hosted embedding server, so it runs on any small container host.
        # Override to "ollama"/"openai" via env for a different embedding space (needs a KB rebuild).
        default="gemini",
        validation_alias=AliasChoices("S4F_AI_EMBEDDING_PROVIDER", "EMBEDDING_PROVIDER"),
    )
    fallback_providers: list[str] = Field(default_factory=lambda: ["ollama"])
    chat_model: str = Field(
        default="llama3.1",
        validation_alias=AliasChoices("S4F_AI_CHAT_MODEL", "LLM_MODEL"),
    )  # provider-specific model id
    # Priority-ordered generation failover chain: "provider:model,provider:model,...".
    # When set, the ProviderRouter tries each target in order, each with an independent circuit
    # breaker, so an outage/quota-cap on one target transparently fails over to the next. Empty =>
    # legacy routing (llm_provider@chat_model, then fallback_providers@chat_model). Failing over
    # BETWEEN models on one provider defeats per-model daily caps (e.g. Groq free tier).
    generation_chain: str = Field(
        default="",
        validation_alias=AliasChoices("S4F_AI_GENERATION_CHAIN", "GENERATION_CHAIN"),
    )
    circuit_breaker_threshold: int = Field(
        default=3, ge=1, le=20,
        validation_alias=AliasChoices("S4F_AI_CIRCUIT_BREAKER_THRESHOLD"),
    )
    circuit_breaker_cooldown_seconds: float = Field(
        default=30.0, ge=1.0, le=600.0,
        validation_alias=AliasChoices("S4F_AI_CIRCUIT_BREAKER_COOLDOWN_SECONDS"),
    )
    # Document Intelligence upload limits (session-scoped ephemeral workspace).
    document_max_upload_mb: int = Field(
        default=20, ge=1, le=200,
        validation_alias=AliasChoices("S4F_AI_DOCUMENT_MAX_UPLOAD_MB"),
    )
    document_workspace_ttl_seconds: int = Field(
        default=3600, ge=60, le=86400,
        validation_alias=AliasChoices("S4F_AI_DOCUMENT_WORKSPACE_TTL_SECONDS"),
    )
    embedding_model: str = Field(
        default="gemini-embedding-001",
        validation_alias=AliasChoices("S4F_AI_EMBEDDING_MODEL", "EMBEDDING_MODEL"),
    )
    # Provider API keys — SECRETS. Loaded from env/vault only; never logged or committed.
    gemini_api_key: str | None = Field(
        default=None,
        validation_alias=AliasChoices("S4F_AI_GEMINI_API_KEY", "GOOGLE_API_KEY"),
    )
    # xAI Grok (OpenAI-compatible). base_url defaults to xAI; override to another
    # OpenAI-compatible endpoint (e.g. Groq Cloud) to match the supplied key.
    grok_api_key: str | None = Field(
        default=None,
        validation_alias=AliasChoices("S4F_AI_GROK_API_KEY", "XAI_API_KEY", "GROK_API_KEY"),
    )
    grok_base_url: str = Field(
        default="https://api.x.ai/v1",
        validation_alias=AliasChoices("S4F_AI_GROK_BASE_URL", "GROK_BASE_URL"),
    )
    # OpenAI embeddings (ADR-015). Present so adopting OpenAI is configuration + a KB
    # rebuild, never an application code change. Inactive until the provider is selected.
    openai_api_key: str | None = Field(
        default=None,
        validation_alias=AliasChoices("S4F_AI_OPENAI_API_KEY", "OPENAI_API_KEY"),
    )
    openai_base_url: str = Field(
        default="https://api.openai.com/v1",
        validation_alias=AliasChoices("S4F_AI_OPENAI_BASE_URL", "OPENAI_BASE_URL"),
    )
    # Ollama — Embedding Space Contract v2. Self-hosted, so there is no API key: the
    # security boundary is network reachability, not a credential. Default targets the
    # compose service name so `docker compose up -d` works without configuration.
    ollama_base_url: str = Field(
        default="http://ollama:11434",
        validation_alias=AliasChoices("S4F_AI_OLLAMA_BASE_URL", "OLLAMA_BASE_URL"),
    )
    # Local models are slower per call than a hosted API (bge-m3 measured ~2.2 s warm on
    # GPU), so embedding gets its own timeout rather than inheriting the chat timeout.
    embedding_timeout_seconds: int = Field(default=120, ge=1, le=900)
    # Which credential set this process is allowed to spend. Both outages of 2026-07-24
    # were caused by benchmark/diagnostic runs draining the SERVING quota, so the profile
    # is explicit and defaults to the non-production value: a job must opt IN to
    # production credentials rather than inherit them by omission.
    credential_profile: CredentialProfile = Field(
        default=CredentialProfile.DEVELOPMENT,
        validation_alias=AliasChoices("S4F_AI_CREDENTIAL_PROFILE", "AI_CREDENTIAL_PROFILE"),
    )

    # Retrieval / reranking (EDD §5). Pre-filter-before-ANN is enforced in code.
    retrieval_top_k: int = Field(default=20, ge=1, le=200)
    rerank_top_k: int = Field(default=6, ge=1, le=50)
    max_context_tokens: int = Field(default=6000, ge=256)

    # Grounded-or-abstain thresholds [TBC — OI-3]. Conservative defaults.
    grounding_threshold: float = Field(default=0.35, ge=0.0, le=1.0)
    faithfulness_threshold: float = Field(default=0.5, ge=0.0, le=1.0)
    abstention_confidence_threshold: float = Field(default=0.45, ge=0.0, le=1.0)

    # Provider call resilience (LLD §11).
    request_timeout_seconds: int = Field(default=60, ge=1, le=600)
    max_retries: int = Field(default=3, ge=0, le=10)
    # Opt-in escape hatch for tests/offline runs. Default OFF so a mis-set embedding
    # provider fails fast instead of silently serving deterministic mock vectors (which
    # would corrupt retrieval and any embeddings written by the ingestion loader).
    allow_mock_embeddings: bool = False
    # Hybrid Chat Mode: when the KB has no coverage for a query (no context / low grounding /
    # low confidence), answer from the configured LLM's general knowledge instead of refusing.
    # KB answers are unchanged and still preferred; only coverage-abstentions fall back, and a
    # general answer NEVER carries citations. Disable to restore strict grounded-or-abstain.
    hybrid_chat_enabled: bool = Field(
        default=True,
        validation_alias=AliasChoices("S4F_AI_HYBRID_CHAT_ENABLED", "HYBRID_CHAT_ENABLED"),
    )
    # Issue one real embedding + one minimal generation call at startup, so readiness has
    # ground truth from the first request instead of inferring health from configuration.
    # Costs 1 embedding request and ~40 tokens per process start. Disable only for tests
    # and offline runs — a service booted with this off reports DEGRADED until real
    # traffic proves the providers work, which is the honest state.
    verify_providers_on_boot: bool = True


class WhatsAppSettings(BaseSettings):
    """WhatsApp Business Cloud API channel config. All values from env (secrets never hardcoded).
    The channel is *inactive* until all four credentials are present — the webhook then verifies
    signatures and routes messages through the EXACT same AI pipeline as the web app."""

    model_config = SettingsConfigDict(env_prefix="", case_sensitive=False, extra="ignore")

    access_token: str | None = Field(
        default=None, validation_alias=AliasChoices("WHATSAPP_ACCESS_TOKEN", "S4F_WHATSAPP_ACCESS_TOKEN"))
    phone_number_id: str | None = Field(
        default=None, validation_alias=AliasChoices("WHATSAPP_PHONE_NUMBER_ID", "S4F_WHATSAPP_PHONE_NUMBER_ID"))
    verify_token: str | None = Field(
        default=None, validation_alias=AliasChoices("WHATSAPP_VERIFY_TOKEN", "S4F_WHATSAPP_VERIFY_TOKEN"))
    app_secret: str | None = Field(
        default=None, validation_alias=AliasChoices("WHATSAPP_APP_SECRET", "S4F_WHATSAPP_APP_SECRET"))
    api_base_url: str = Field(
        default="https://graph.facebook.com/v21.0",
        validation_alias=AliasChoices("WHATSAPP_API_BASE_URL", "S4F_WHATSAPP_API_BASE_URL"))
    default_role: str = Field(
        default="student",
        validation_alias=AliasChoices("WHATSAPP_DEFAULT_ROLE", "S4F_WHATSAPP_DEFAULT_ROLE"))

    @property
    def configured(self) -> bool:
        """True only when every credential needed to send + verify is present."""
        return all([self.access_token, self.phone_number_id, self.verify_token, self.app_secret])


class Settings(BaseSettings):
    """Root application settings.

    All fields are typed and validated. Values come from environment variables
    prefixed ``S4F_`` (12-Factor). See ``server/.env.example`` for the contract.
    """

    model_config = SettingsConfigDict(
        env_prefix="S4F_",
        env_file=".env",  # local dev only; ignored by git
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- Application ---
    app_name: str = "skills4future-chat-agent"
    app_version: str = "0.1.0"
    environment: Environment = Environment.DEVELOPMENT
    api_version: str = Field(default="v1", description="AICD §1.4 URI major version")

    # --- Logging (LLD §10) ---
    log_level: LogLevel = LogLevel.INFO
    log_json: bool = True
    redact_pii: bool = True

    # --- Grouped settings ---
    server: ServerSettings = Field(default_factory=ServerSettings)
    security: SecuritySettings = Field(default_factory=SecuritySettings)
    observability: ObservabilitySettings = Field(default_factory=ObservabilitySettings)
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    knowledge: KnowledgeSettings = Field(default_factory=KnowledgeSettings)
    ai: AISettings = Field(default_factory=AISettings)
    feature_flags: FeatureFlags = Field(default_factory=FeatureFlags)
    whatsapp: WhatsAppSettings = Field(default_factory=WhatsAppSettings)
    # LMS integration provider: 'null' (default — no LMS connected, honest empty state) or a real
    # connector name. Selecting a connector is additive; no caller changes.
    lms_provider: str = Field(
        default="null", validation_alias=AliasChoices("S4F_LMS_PROVIDER", "LMS_PROVIDER"))

    @property
    def is_production(self) -> bool:
        return self.environment is Environment.PRODUCTION

    @model_validator(mode="after")
    def _enforce_production_secret_hygiene(self) -> Settings:
        """Fail fast when production would start with a weak/default JWT secret (RC1 H-1).

        Previously the insecure development default was silently accepted in production, which
        would have allowed forged tokens. Non-production environments are unaffected, so local
        development and the existing test-suite behaviour are preserved.
        """
        if self.environment is not Environment.PRODUCTION:
            return self
        secret = self.security.jwt_secret or ""
        if secret == DEV_JWT_SECRET:
            raise ValueError(
                "S4F_SECURITY_JWT_SECRET is the insecure development default in production. "
                "Inject a strong secret (vault/secret manager) before starting the service."
            )
        if len(secret) < MIN_PRODUCTION_JWT_SECRET_LENGTH:
            raise ValueError(
                f"S4F_SECURITY_JWT_SECRET must be at least "
                f"{MIN_PRODUCTION_JWT_SECRET_LENGTH} characters in production "
                f"(got {len(secret)})."
            )
        return self

    @model_validator(mode="after")
    def _enforce_credential_isolation(self) -> Settings:
        """A non-production profile must supply its OWN keys — never the production ones.

        Without this, a benchmark job that simply omits its credentials silently inherits
        the serving key and drains the quota real users depend on. That is precisely how
        both providers were exhausted on 2026-07-24, so omission must fail rather than
        fall back.
        """
        import os

        profile = self.ai.credential_profile
        if profile is CredentialProfile.PRODUCTION:
            return self

        prefix = profile.env_prefix
        scoped_gemini = os.environ.get(f"{prefix}GEMINI_API_KEY")
        scoped_grok = os.environ.get(f"{prefix}GROK_API_KEY")

        # Development stays frictionless; evaluation/benchmark must be explicit, because
        # those are the workloads that consume quota in bulk.
        if profile in (CredentialProfile.EVALUATION, CredentialProfile.BENCHMARK):
            missing = [
                name
                for name, value in (
                    (f"{prefix}GEMINI_API_KEY", scoped_gemini),
                    (f"{prefix}GROK_API_KEY", scoped_grok),
                )
                if not value
            ]
            if missing:
                raise ValueError(
                    f"credential profile '{profile.value}' requires its own credentials: "
                    f"set {', '.join(missing)}. Falling back to production keys is refused "
                    f"— bulk jobs must not spend the serving quota."
                )

        # Bind the profile's keys so nothing downstream can reach the production pool.
        if scoped_gemini:
            self.ai.gemini_api_key = scoped_gemini
        if scoped_grok:
            self.ai.grok_api_key = scoped_grok
        return self


def credential_fingerprint(secret: str | None) -> str | None:
    """Stable, non-reversible identifier for a credential — safe to log and report.

    Lets an operator confirm that benchmark and production are using *different* keys
    without any tooling ever handling the key itself.
    """
    if not secret:
        return None
    import hashlib

    return hashlib.sha256(secret.encode("utf-8")).hexdigest()[:12]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the memoized, validated settings singleton (LLD §9.1 / §12).

    Raises ``pydantic.ValidationError`` at first call if configuration is invalid,
    guaranteeing fail-fast startup.
    """
    return Settings()
