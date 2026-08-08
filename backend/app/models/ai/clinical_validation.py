"""
Clinical Validation ORM models.

Defines `ClinicalValidationReport` and `ClinicalValidationIssue` models for auditing,
AI-assisted anomaly detection (impossible values, missing values, invalid dates, duplicate fields, conflicting values),
confidence scoring, and clinician review flagging.
"""

from __future__ import annotations

import enum
import uuid
from typing import Any, Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel


class AnomalyTypeEnum(str, enum.Enum):
    """Categories of detected validation anomalies."""

    IMPOSSIBLE_VALUE = "IMPOSSIBLE_VALUE"
    MISSING_VALUE = "MISSING_VALUE"
    INVALID_DATE = "INVALID_DATE"
    DUPLICATE_FIELD = "DUPLICATE_FIELD"
    CONFLICTING_VALUES = "CONFLICTING_VALUES"


class IssueSeverityEnum(str, enum.Enum):
    """Severity levels for validation issues."""

    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class ValidationOverallStatusEnum(str, enum.Enum):
    """Overall status of clinical validation report."""

    PASSED = "PASSED"
    FAILED = "FAILED"
    NEEDS_MANUAL_REVIEW = "NEEDS_MANUAL_REVIEW"
    WARNING = "WARNING"


class IssueResolutionStatusEnum(str, enum.Enum):
    """Clinician resolution status for individual validation issue."""

    UNRESOLVED = "UNRESOLVED"
    APPROVED = "APPROVED"
    CORRECTED = "CORRECTED"
    DISMISSED = "DISMISSED"


class ClinicalValidationReport(BaseModel):
    """
    ORM entity tracking AI-assisted clinical validation runs.
    
    Stores aggregate quality score, confidence score, issue counts, and flags uncertain records for manual review.
    """

    __tablename__ = "clinical_validation_reports"
    __table_args__ = (
        CheckConstraint(
            "overall_quality_score >= 0.0 AND overall_quality_score <= 1.0",
            name="ck_clinical_val_report_quality",
        ),
        CheckConstraint(
            "confidence_score >= 0.0 AND confidence_score <= 1.0",
            name="ck_clinical_val_report_confidence",
        ),
        {"schema": "ai"},
    )

    target_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="RAW_TEXT",
        index=True,
        comment="Validated target object type: ENTITY_JOB, STRUCTURED_JOB, DOCUMENT, RAW_TEXT",
    )
    target_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
        index=True,
        comment="Optional reference ID of target document or extraction job",
    )
    overall_quality_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=1.0,
        comment="Data quality score from 0.0 to 1.0",
    )
    confidence_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=1.0,
        comment="Refined extraction confidence score after anomaly penalties",
    )
    validation_status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=ValidationOverallStatusEnum.PASSED.value,
        index=True,
        comment="Validation outcome: PASSED, FAILED, NEEDS_MANUAL_REVIEW, WARNING",
    )
    review_required: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        index=True,
        comment="Flag indicating manual clinician review is required",
    )
    total_issues_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Total count of detected validation issues",
    )
    impossible_values_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Count of impossible/out-of-bounds values",
    )
    missing_values_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Count of missing mandatory values",
    )
    invalid_dates_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Count of invalid/future/unparseable dates",
    )
    duplicate_fields_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Count of duplicate extracted fields",
    )
    conflicting_values_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Count of clinical/logical contradictions",
    )
    summary_notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Summary narrative of validation findings",
    )
    reviewed_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("security.users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="User ID of clinician reviewer",
    )
    reviewed_at: Mapped[Optional[Any]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Timestamp when review was completed",
    )

    # Relationships
    issues: Mapped[list[ClinicalValidationIssue]] = relationship(
        "ClinicalValidationIssue",
        back_populates="report",
        cascade="all, delete-orphan",
        order_by="ClinicalValidationIssue.created_at",
    )


class ClinicalValidationIssue(BaseModel):
    """
    ORM model representing an individual validation anomaly detected by AI-assisted rules.
    """

    __tablename__ = "clinical_validation_issues"
    __table_args__ = (
        {"schema": "ai"},
    )

    report_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("ai.clinical_validation_reports.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Foreign key linking issue to parent validation report",
    )
    anomaly_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
        comment="Anomaly category: IMPOSSIBLE_VALUE, MISSING_VALUE, INVALID_DATE, DUPLICATE_FIELD, CONFLICTING_VALUES",
    )
    severity: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default=IssueSeverityEnum.MEDIUM.value,
        index=True,
        comment="Severity level: HIGH, MEDIUM, LOW",
    )
    field_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="Affected clinical field or attribute name",
    )
    raw_value: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Raw extracted value string",
    )
    normalized_value: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSONB,
        nullable=True,
        comment="Normalized value dict",
    )
    message: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Explanation of validation failure",
    )
    suggested_action: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Clinician remediation suggestion",
    )
    is_flagged_for_review: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        index=True,
        comment="Flag indicating this item requires clinician review",
    )
    resolution_status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=IssueResolutionStatusEnum.UNRESOLVED.value,
        index=True,
        comment="Resolution status: UNRESOLVED, APPROVED, CORRECTED, DISMISSED",
    )

    # Relationship
    report: Mapped[ClinicalValidationReport] = relationship(
        "ClinicalValidationReport",
        back_populates="issues",
    )
