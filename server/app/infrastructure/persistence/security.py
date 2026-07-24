"""Database security foundation (EDD §14). PLACEHOLDERS ONLY — no live policies.

This module declares the *intended* least-privilege database roles and the set of
tables that will carry Row-Level Security, so later phases apply them via dedicated
migrations. Phase 2.2 does NOT create policies (per constraints) — it establishes the
contract and the enable-list.

References: EDD §14 (Security Design), SIDA §5/§6.
"""

from __future__ import annotations

from enum import Enum


class DatabaseRole(str, Enum):
    """Least-privilege database roles (EDD §14). Created via a security migration later.

    * ``APP_RW``          — application read/write (business tables).
    * ``APP_RO``          — read-only (retrieval / analytics read paths, replicas).
    * ``INGESTION_WRITER``— ingestion workers (write drafts/chunks/embeddings).
    * ``AUDIT_APPENDER``  — append-only to audit_logs (no UPDATE/DELETE).
    * ``ANALYTICS_RO``    — analytics rollups read-only (PII-minimized views).
    """

    APP_RW = "s4f_app_rw"
    APP_RO = "s4f_app_ro"
    INGESTION_WRITER = "s4f_ingestion_writer"
    AUDIT_APPENDER = "s4f_audit_appender"
    ANALYTICS_RO = "s4f_analytics_ro"


# Tables that WILL have Row-Level Security enabled (EDD §14). RLS keys on tenant_id
# (multi-tenant reservation) and, for content, on role scope. Policies are authored in
# a dedicated security migration in a later phase — enabling this list without policies
# would default-deny, so it is applied together with the policies (not now).
RLS_ENABLED_TABLES: tuple[str, ...] = (
    "users",
    "chat_sessions",
    "messages",
    "documents",
    "chunks",
    "chunk_metadata",
    "embeddings",
    "kb_versions",
    "feature_flags",
    "analytics_rollups",
)

# Append-only tables (no UPDATE/DELETE grants for any app role) — enforced via grants
# in the security migration (EDD §10 immutable audit).
APPEND_ONLY_TABLES: tuple[str, ...] = ("audit_logs",)


# Encryption hooks (EDD §14): at-rest encryption is a storage/KMS concern (SIDA §6),
# applied at the volume/tablespace and backup layer — NOT in the ORM. Column-level
# encryption for any future sensitive field would be introduced here as a TypeDecorator;
# none is required in Phase 2.2 (no sensitive plaintext is stored — credentials are
# hashed, secrets live in the vault).
ENCRYPTION_NOTE = (
    "At-rest encryption is provided by the managed storage layer + KMS (SIDA §6). "
    "No application-level column encryption is needed in Phase 2.2."
)
