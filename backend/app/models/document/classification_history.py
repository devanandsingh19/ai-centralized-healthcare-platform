"""
DocumentClassificationHistory ORM model representing `document.document_classification_history`.

Audit log entity tracking automated document classification attempts, categories, confidence scores, and rule match details.
"""

from __future__ import annotations

import uuid
from typing import Any, Optional

from sqlalchemy import CheckConstraint, Float, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel


class DocumentClassificationHistory(BaseModel):
    """ORM entity storing medical document classification history."""

    __tablename__ = "document_classification_history"
    __table_args__ = (
        CheckConstraint(
            "confidence_score >= 0.0 AND confidence_score <= 1.0",
            name="ck_doc_class_history_confidence",
        ),
        {"schema": "document"},
    )

    document_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.medical_documents.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Optional foreign key linking to core medical document metadata",
    )
    job_id: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        index=True,
        comment="Optional linked OCR or background job ID",
    )
    classified_category: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
        comment="Classified category: prescription, lab_report, discharge_summary, referral_letter, radiology_report, clinical_note, insurance_document, unknown",
    )
    confidence_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=0.0,
        comment="Calculated classification confidence score (0.0 to 1.0)",
    )
    classifier_used: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="rule_based",
        index=True,
        comment="Classifier backend engine: rule_based, ai_classifier",
    )
    extracted_metadata: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSONB,
        nullable=True,
        comment="Extracted document header metadata (title, date, facility, author)",
    )
    rule_matches: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSONB,
        nullable=True,
        comment="Rule match breakdown and scoring contributions",
    )
