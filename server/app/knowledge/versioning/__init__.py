"""Knowledge versioning (EDD §6). Immutable versions + change tracking. No publishing."""

from app.knowledge.versioning.manager import VersionManager

__all__ = ["VersionManager"]
