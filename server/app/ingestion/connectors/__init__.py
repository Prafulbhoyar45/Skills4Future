"""Connectors (Phase 3.1). Abstract base + source implementations.

Website is the first connector; PDF/DOCX/PPT (and future SharePoint/Confluence/GitHub Wiki/S3/
REST/local folders) subclass the same base and run the same pipeline.
"""

from app.ingestion.connectors.base import Connector, ExtractResult

__all__ = ["Connector", "ExtractResult"]
