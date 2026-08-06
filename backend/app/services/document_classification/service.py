"""
DocumentClassificationService Facade Orchestrator.

High-level service managing document classification, header metadata extraction,
and classification history audit log persistence.
"""

from __future__ import annotations

import logging
import uuid
from typing import Optional, Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document.classification_history import DocumentClassificationHistory
from app.schemas.document.classification import (
    ClassificationResult,
    ClassifierEngineType,
    DocumentCategoryEnum,
)
from app.services.document_classification.factory import (
    DocumentClassifierFactory,
    get_classifier_factory,
)

logger = logging.getLogger(__name__)


class DocumentClassificationService:
    """High-level service facade for document classification and audit history."""

    def __init__(self, factory: Optional[DocumentClassifierFactory] = None) -> None:
        self.factory = factory or get_classifier_factory()

    async def classify_document(
        self,
        text: str,
        document_id: Optional[uuid.UUID] = None,
        job_id: Optional[str] = None,
        classifier_type: Optional[str | ClassifierEngineType] = None,
        db: Optional[AsyncSession] = None,
    ) -> ClassificationResult:
        """
        Classify document text string, extract header metadata, and persist audit history.

        :param text: Document raw or OCR extracted text string.
        :param document_id: Optional linked core medical document ID.
        :param job_id: Optional linked OCR job ID.
        :param classifier_type: Classifier engine selection.
        :param db: Optional AsyncSession for history DB persistence.
        :return: ClassificationResult model.
        """
        classifier = self.factory.get_classifier(classifier_type)
        logger.info(f"[DocumentClassificationService] Classifying document (classifier={classifier.name}, doc_id={document_id})")

        result = await classifier.classify_text(text)

        if db is not None:
            try:
                history_record = DocumentClassificationHistory(
                    document_id=document_id,
                    job_id=job_id,
                    classified_category=result.classified_category.value,
                    confidence_score=result.confidence_score,
                    classifier_used=result.classifier_used,
                    extracted_metadata=result.extracted_metadata.model_dump() if result.extracted_metadata else None,
                    rule_matches={"matches": [m.model_dump() for m in result.rule_matches]},
                )
                db.add(history_record)
                await db.commit()
                await db.refresh(history_record)
                logger.info(f"[DocumentClassificationService] Saved classification history record (id={history_record.id})")
            except Exception as db_err:
                logger.error(f"[DocumentClassificationService] Failed to persist history record: {db_err}")

        return result

    async def get_classification_history(
        self,
        db: AsyncSession,
        document_id: uuid.UUID,
    ) -> Sequence[DocumentClassificationHistory]:
        """Retrieve classification audit history records for a document ID."""
        stmt = (
            select(DocumentClassificationHistory)
            .where(DocumentClassificationHistory.document_id == document_id)
            .order_by(DocumentClassificationHistory.created_at.desc())
        )
        res = await db.execute(stmt)
        return res.scalars().all()


_default_classification_service = DocumentClassificationService()


def get_document_classification_service() -> DocumentClassificationService:
    """Return default singleton DocumentClassificationService instance."""
    return _default_classification_service
