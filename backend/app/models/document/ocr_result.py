"""
OCRProcessingResult ORM model representing `document.ocr_processing_results`.

Stores OCR job execution metadata, extracted full text, page-by-page text, confidence metrics, and processing logs.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel


class OCRProcessingResult(BaseModel):
    """ORM entity storing document and image OCR processing outputs."""

    __tablename__ = "ocr_processing_results"
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'processing', 'completed', 'failed', 'cancelled')",
            name="ck_ocr_processing_results_status",
        ),
        CheckConstraint(
            "average_confidence IS NULL OR (average_confidence >= 0.0 AND average_confidence <= 1.0)",
            name="ck_ocr_processing_results_confidence",
        ),
        {"schema": "document"},
    )

    job_id: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        unique=True,
        index=True,
        comment="Unique OCR background job identifier e.g. ocr-job-uuid",
    )
    document_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.medical_documents.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Optional foreign key linking to core medical document metadata",
    )
    file_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Original file name e.g. lab_report.pdf",
    )
    file_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
        comment="Detected format e.g. pdf, jpeg, png, tiff, bmp",
    )
    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="pending",
        index=True,
        comment="Job status: pending, processing, completed, failed, cancelled",
    )
    engine_used: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="mock",
        index=True,
        comment="OCR engine used e.g. tesseract, easyocr, mock",
    )
    total_pages: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        comment="Total pages processed in PDF or multi-page image",
    )
    full_text: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Aggregated full extracted OCR text",
    )
    average_confidence: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True,
        comment="Average confidence score across extracted text blocks (0.0 to 1.0)",
    )
    processing_time_seconds: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True,
        comment="Total OCR processing duration in seconds",
    )
    error_message: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Failure error traceback or descriptive reason if status=failed",
    )
    pages_data: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSONB,
        nullable=True,
        comment="Structured page-by-page OCR extraction payload with bounding boxes and line data",
    )
