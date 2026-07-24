"""Parser framework + content normalization (EDD §6). Interfaces + stdlib parsers."""

from app.knowledge.parsers.base import (
    BlockType,
    ContentBlock,
    ParsedDocument,
    Parser,
    UnsupportedFormatError,
)
from app.knowledge.parsers.normalization import NormalizationPipeline, normalize_text
from app.knowledge.parsers.registry import ParserRegistry, build_default_registry

__all__ = [
    "Parser",
    "ParsedDocument",
    "ContentBlock",
    "BlockType",
    "UnsupportedFormatError",
    "ParserRegistry",
    "build_default_registry",
    "NormalizationPipeline",
    "normalize_text",
]
