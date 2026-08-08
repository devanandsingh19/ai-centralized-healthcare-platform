"""
Document Processing Pipeline package.

Exports pipeline manager, service singleton, and orchestration helpers.
"""

from app.services.document_pipeline.pipeline_manager import DocumentProcessingPipelineManager
from app.services.document_pipeline.service import (
    DocumentProcessingPipelineService,
    get_document_pipeline_service,
)

__all__ = [
    "DocumentProcessingPipelineManager",
    "DocumentProcessingPipelineService",
    "get_document_pipeline_service",
]
