"""Ingestion configuration (Phase 3.1). Generic + per-connector settings.

Config-driven so connectors and crawl behavior are tunable without code changes. Values are
plain defaults here; a deployment can override via env or a config file in a later step.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class CrawlConfig:
    """Website crawl behavior."""

    root_url: str = "https://skills4future.in/"
    allowed_domains: tuple[str, ...] = ("skills4future.in",)
    max_depth: int = 3
    max_pages: int = 500
    request_timeout_seconds: int = 20
    max_retries: int = 3
    user_agent: str = "Skills4FutureIngestBot/3.1 (+https://skills4future.in)"
    respect_robots: bool = True
    # URL path prefixes that are ALWAYS ignored (authenticated / PII / non-knowledge).
    ignore_path_patterns: tuple[str, ...] = (
        "/login",
        "/signin",
        "/signup",
        "/register",
        "/dashboard",
        "/profile",
        "/account",
        "/progress",
        "/certificate",
        "/student",
        "/admin",
        "/logout",
        "/cart",
        "/checkout",
        "/payment",
        "/wp-admin",
        "/wp-login",
    )
    # File extensions to skip (binaries handled by dedicated connectors later).
    ignore_extensions: tuple[str, ...] = (
        ".pdf",
        ".docx",
        ".pptx",
        ".zip",
        ".png",
        ".jpg",
        ".jpeg",
        ".gif",
        ".svg",
        ".mp4",
        ".mp3",
        ".css",
        ".js",
        ".ico",
        ".woff",
        ".woff2",
    )


@dataclass(frozen=True)
class ValidationConfig:
    min_content_chars: int = 120
    max_content_bytes: int = 2_000_000  # 2 MB normalized cap
    near_duplicate_threshold: float = 0.90  # Jaccard similarity


@dataclass(frozen=True)
class StorageConfig:
    output_dir: str = "./.ingestion-store"
    keep_raw_html: bool = True


@dataclass(frozen=True)
class IngestionConfig:
    crawl: CrawlConfig = field(default_factory=CrawlConfig)
    validation: ValidationConfig = field(default_factory=ValidationConfig)
    storage: StorageConfig = field(default_factory=StorageConfig)


DEFAULT_CONFIG = IngestionConfig()
