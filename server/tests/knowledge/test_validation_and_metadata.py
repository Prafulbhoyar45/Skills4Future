"""Validation + metadata tests (Phase 2.4, DB-free)."""

from __future__ import annotations

import pytest

from app.infrastructure.persistence.enums import DocumentSourceFormat, RoleType
from app.knowledge.metadata import ChunkMetadataSpec, DocumentMetadata, SourceMetadata
from app.knowledge.storage.base import UploadContext
from app.knowledge.validation import (
    ChecksumValidator,
    FileIntegrityValidator,
    FileSizeValidator,
    MetadataValidator,
    SchemaValidator,
    SupportedTypeValidator,
)


def _ctx(data: bytes = b"hello", content_type: str = "text/plain") -> UploadContext:
    return UploadContext(filename="f.txt", content_type=content_type, data=data)


@pytest.mark.unit
def test_file_size_validator() -> None:
    assert FileSizeValidator().validate(_ctx()).valid
    assert not FileSizeValidator().validate(_ctx(data=b"")).valid


@pytest.mark.unit
def test_supported_type_validator() -> None:
    assert SupportedTypeValidator().validate(_ctx()).valid
    assert not SupportedTypeValidator().validate(_ctx(content_type="application/x-evil")).valid


@pytest.mark.unit
def test_checksum_and_integrity() -> None:
    ctx = _ctx()
    assert ChecksumValidator().validate(ctx.data, ctx.checksum()).valid
    assert not ChecksumValidator().validate(ctx.data, "deadbeef").valid
    assert FileIntegrityValidator().validate(ctx).valid


@pytest.mark.unit
def test_metadata_validator_requires_title() -> None:
    meta = DocumentMetadata(
        title="Handbook", source=SourceMetadata(source_format=DocumentSourceFormat.TEXT)
    )
    assert MetadataValidator().validate(meta).valid
    empty = DocumentMetadata(
        title="  ", source=SourceMetadata(source_format=DocumentSourceFormat.TEXT)
    )
    assert not MetadataValidator().validate(empty).valid


@pytest.mark.unit
def test_schema_validator() -> None:
    ok = SchemaValidator().validate(
        {"role_scopes": [RoleType.STUDENT.value], "language": "en"}, ChunkMetadataSpec
    )
    assert ok.valid


@pytest.mark.unit
def test_chunk_metadata_spec_defaults() -> None:
    spec = ChunkMetadataSpec()
    assert spec.language == "en"
    assert spec.role_scopes == []
