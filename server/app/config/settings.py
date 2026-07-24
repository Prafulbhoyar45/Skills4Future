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
DEV_JWT_SECRET = "dev-only-insecure-secret-change-me"
# Minimum acceptable HS256 secret length in production (>= 256-bit equivalent).
MIN_PRODUCTION_JWT_SECRET_LENGTH = 32


class Environment(str, Enum):
    """Deployment environment (SIDA §2, §15)."""

    DEVELOPMENT = "development"
    QA = "qa"
    STAGING = "staging"
    PRODUCTION = "production"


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
    password: str = "s4f_local_dev"     # LOCAL default only; vault-injected in prod
    # Connection pooling (EDD §11 / §12).
    pool_size: int = Field(default=10, ge=1, le=200)
    max_overflow: int = Field(default=20, ge=0, le=200)
    pool_timeout_seconds: int = Field(default=30, ge=1, le=300)
    pool_recycle_seconds: int = Field(default=1800, ge=60)      # recycle every 30m
    pool_pre_ping: bool = True
    statement_timeout_ms: int = Field(default=30_000, ge=0)     # server-side guard
    echo_sql: bool = False                                      # never True in prod
    # Optional dedicated read-replica DSN host (EDD §11 read replicas). Empty = primary.
    read_replica_host: str = ""
    # Vector dimension for pgvector embeddings (EDD §5). [TBC — ARB OI-8].
    embedding_dimension: int = Field(default=1536, ge=1, le=16000)

    def dsn(self, *, driver: str = "psycopg", host: str | None = None) -> str:
        """Build a SQLAlchemy DSN. ``driver='psycopg'`` supports sync + async."""
        h = host or self.host
        return f"postgresql+{driver}://{self.user}:{self.password}@{h}:{self.port}/{self.name}"


class ServerSettings(BaseSettings):
    """HTTP server / API framework settings (LLD §5, AICD §3). Prefix ``S4F_SERVER_``."""

    model_config = SettingsConfigDict(env_prefix="S4F_SERVER_", extra="ignore")

    host: str = "0.0.0.0"                                       # noqa: S104 - container bind
    port: int = Field(default=8000, ge=1, le=65535)
    root_path: str = ""                                         # behind a proxy prefix
    # Max request body size (bytes) — request-size limit (SIDA §6). 10 MiB default.
    max_request_body_bytes: int = Field(default=10 * 1024 * 1024, ge=1024)
    gzip_min_size_bytes: int = Field(default=1024, ge=0)        # AICD §3 compression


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
    enable_hsts: bool = False                                   # enabled at edge in prod
    # Rate limiting (Phase 2.6 — AICD §3/§13). In-process limiter; Redis-backed seam later.
    rate_limit_enabled: bool = False
    rate_limit_per_minute: int = Field(default=60, ge=1)
    rate_limit_burst: int = Field(default=20, ge=1)
    csrf_protection_enabled: bool = False

    # --- JWT (Phase 2.6 — AICD §6). Secret is vault-injected in prod (SIDA §5). ---
    jwt_secret: str = DEV_JWT_SECRET   # LOCAL default; MUST be overridden in production
    jwt_algorithm: str = "HS256"                              # RS256/OIDC is a [TBC] seam (OI-6)
    jwt_issuer: str = "skills4future"
    jwt_audience: str = "skills4future-api"
    access_token_ttl_seconds: int = Field(default=3600, ge=60)


class ObservabilitySettings(BaseSettings):
    """Observability config (HLD §14, SIDA §10). Prefix ``S4F_OBS_``."""

    model_config = SettingsConfigDict(env_prefix="S4F_OBS_", extra="ignore")

    metrics_enabled: bool = True
    tracing_enabled: bool = False                              # OTel SDK wired in Infra phase
    service_name: str = "skills4future-server"


class KnowledgeSettings(BaseSettings):
    """Knowledge management settings (Phase 2.4, EDD §6). Prefix ``S4F_KB_``.

    Governs storage backend and validation limits. The chosen embedding model /
    chunking parameters are AI-phase concerns and are intentionally absent here.
    """

    model_config = SettingsConfigDict(env_prefix="S4F_KB_", extra="ignore")

    storage_backend: str = "local"                             # local | object
    local_storage_path: str = "./.knowledge-store"            # dev only; git-ignored
    object_storage_bucket: str = ""                            # set when backend=object
    max_file_size_bytes: int = Field(default=25 * 1024 * 1024, ge=1)   # 25 MiB default
    # Supported source formats (EDD §6 / FR-5.1). Must map to DocumentSourceFormat.
    supported_formats: list[str] = Field(
        default_factory=lambda: ["pdf", "docx", "html", "text", "faq"]
    )
    # Chunking framework defaults (structure only — NO embeddings this phase).
    default_chunk_size: int = Field(default=1000, ge=1)        # characters (fixed strategy)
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
        default="ollama",
        validation_alias=AliasChoices("S4F_AI_EMBEDDING_PROVIDER", "EMBEDDING_PROVIDER"),
    )
    fallback_providers: list[str] = Field(default_factory=lambda: ["ollama"])
    chat_model: str = Field(
        default="llama3.1",
        validation_alias=AliasChoices("S4F_AI_CHAT_MODEL", "LLM_MODEL"),
    )  # provider-specific model id
    embedding_model: str = Field(
        default="nomic-embed-text",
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


class Settings(BaseSettings):
    """Root application settings.

    All fields are typed and validated. Values come from environment variables
    prefixed ``S4F_`` (12-Factor). See ``server/.env.example`` for the contract.
    """

    model_config = SettingsConfigDict(
        env_prefix="S4F_",
        env_file=".env",          # local dev only; ignored by git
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


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the memoized, validated settings singleton (LLD §9.1 / §12).

    Raises ``pydantic.ValidationError`` at first call if configuration is invalid,
    guaranteeing fail-fast startup.
    """
    return Settings()
