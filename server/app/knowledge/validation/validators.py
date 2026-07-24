"""Knowledge validation (EDD §6, SRS FR-5). Deterministic; NO AI validation.

Each validator returns a structured result so the registration service / worker can
aggregate failures and report per-document status (FR-5.7). Validators are small,
composable, and side-effect-free (except DuplicateDetector which reads the repo).
"""

from __future__ import annotations

from dataclasses import dataclass

from pydantic import BaseModel, ValidationError

from app.knowledge.metadata.schemas import DocumentMetadata
from app.knowledge.policies import format_for_mime, is_supported_format, max_file_size_bytes
from app.knowledge.storage.base import UploadContext
from app.knowledge.storage.checksum import sha256_bytes


@dataclass(frozen=True)
class ValidationOutcome:
    valid: bool
    errors: list[str]

    @staticmethod
    def ok() -> "ValidationOutcome":
        return ValidationOutcome(True, [])

    @staticmethod
    def fail(*errors: str) -> "ValidationOutcome":
        return ValidationOutcome(False, list(errors))


class FileSizeValidator:
    def validate(self, context: UploadContext) -> ValidationOutcome:
        limit = max_file_size_bytes()
        if context.size_bytes == 0:
            return ValidationOutcome.fail("file is empty")
        if context.size_bytes > limit:
            return ValidationOutcome.fail(f"file exceeds max size ({context.size_bytes} > {limit})")
        return ValidationOutcome.ok()


class SupportedTypeValidator:
    def validate(self, context: UploadContext) -> ValidationOutcome:
        fmt = format_for_mime(context.content_type)
        if fmt is None:
            return ValidationOutcome.fail(f"unsupported MIME type '{context.content_type}'")
        if not is_supported_format(fmt):
            return ValidationOutcome.fail(f"format '{fmt.value}' not enabled")
        return ValidationOutcome.ok()


class ChecksumValidator:
    def validate(self, data: bytes, expected_checksum: str) -> ValidationOutcome:
        actual = sha256_bytes(data)
        if actual != expected_checksum:
            return ValidationOutcome.fail("checksum mismatch")
        return ValidationOutcome.ok()


class FileIntegrityValidator:
    """Basic integrity: non-empty + self-consistent checksum."""

    def validate(self, context: UploadContext) -> ValidationOutcome:
        if context.size_bytes == 0:
            return ValidationOutcome.fail("empty content")
        # The checksum is derived from the same bytes, so this asserts determinism.
        if sha256_bytes(context.data) != context.checksum():
            return ValidationOutcome.fail("checksum is not reproducible")
        return ValidationOutcome.ok()


class MetadataValidator:
    def validate(self, metadata: DocumentMetadata) -> ValidationOutcome:
        errors: list[str] = []
        if not metadata.title.strip():
            errors.append("title is required")
        # Role scope may be empty at registration (assigned during classification); warn-free.
        return ValidationOutcome(not errors, errors)


class SchemaValidator:
    """Validate an arbitrary payload dict against a pydantic model (schema validation)."""

    def validate(self, payload: dict, model: type[BaseModel]) -> ValidationOutcome:
        try:
            model.model_validate(payload)
            return ValidationOutcome.ok()
        except ValidationError as exc:
            return ValidationOutcome(False, [str(e) for e in exc.errors()])


class DuplicateDetector:
    """Detect duplicate content by content-addressed storage reference (EDD §6).

    Uses the checksum-encoded ``storage_ref`` so identical bytes are recognized without a
    dedicated column (no schema change to the frozen model).
    """

    def __init__(self, document_repository) -> None:  # type: ignore[no-untyped-def]
        self._repo = document_repository

    async def is_duplicate(self, checksum: str) -> bool:
        ref = f"local://{checksum}"
        existing = await self._repo.find_by_storage_ref(ref)
        return existing is not None
