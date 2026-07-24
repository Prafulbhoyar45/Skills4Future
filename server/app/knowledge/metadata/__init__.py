"""Knowledge metadata value objects (EDD §5/§6)."""

from app.knowledge.metadata.schemas import (
    ApprovalMetadata,
    ChunkMetadataSpec,
    ClassificationMetadata,
    CurriculumMetadata,
    DocumentMetadata,
    LanguageMetadata,
    LifecycleMetadata,
    RetentionMetadata,
    SourceMetadata,
    VersionMetadata,
)

__all__ = [
    "DocumentMetadata",
    "ChunkMetadataSpec",
    "SourceMetadata",
    "ClassificationMetadata",
    "LanguageMetadata",
    "CurriculumMetadata",
    "RetentionMetadata",
    "VersionMetadata",
    "ApprovalMetadata",
    "LifecycleMetadata",
]
