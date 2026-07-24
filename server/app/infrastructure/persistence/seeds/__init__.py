"""Reference-data seeds (EDD §9). Idempotent; no demo users; no sensitive data."""

from app.infrastructure.persistence.seeds.reference_data import seed_reference_data

__all__ = ["seed_reference_data"]
