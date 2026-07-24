"""Document registration (EDD §6). Registers & tracks documents; no upload API."""

from app.knowledge.documents.registration import (
    DocumentRegistrationService,
    RegistrationResult,
)

__all__ = ["DocumentRegistrationService", "RegistrationResult"]
