"""
Clinical Validation Service.

Orchestrates AI-assisted clinical data validation, audit report generation,
confidence score calculation, manual review flagging, and clinician issue resolutions.
"""

from __future__ import annotations

import inspect
import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Optional, Tuple

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.ai.clinical_validation import (
    ClinicalValidationIssue,
    ClinicalValidationReport,
    IssueResolutionStatusEnum,
    ValidationOverallStatusEnum,
)
from app.schemas.ai.clinical_validation import ResolveValidationIssueItem
from app.services.clinical_validation.engine import AIAssistedValidationEngine

logger = logging.getLogger(__name__)


class ClinicalValidationService:
    """Service providing AI-assisted clinical validation, report generation, and issue resolution."""

    async def validate_payload(
        self,
        db: AsyncSession,
        payload: dict[str, Any],
        target_type: str = "RAW_TEXT",
        target_id: Optional[uuid.UUID] = None,
        user_id: Optional[uuid.UUID] = None,
    ) -> ClinicalValidationReport:
        """
        Validate medical data payload using AI-assisted rules, compute confidence scores, and stage report.

        NOTE: Does NOT modify operational patient database records automatically.
        """
        if not payload:
            raise ValueError("Validation payload dictionary cannot be empty.")

        engine = AIAssistedValidationEngine()
        issues, quality_score, conf_score, val_status, rev_required, counts = engine.validate_payload(payload)

        # Build issue ORM models
        issue_models: list[ClinicalValidationIssue] = []
        for iss in issues:
            issue_models.append(
                ClinicalValidationIssue(
                    anomaly_type=iss.anomaly_type.value if hasattr(iss.anomaly_type, "value") else str(iss.anomaly_type),
                    severity=iss.severity.value if hasattr(iss.severity, "value") else str(iss.severity),
                    field_name=iss.field_name,
                    raw_value=iss.raw_value,
                    normalized_value=iss.normalized_value,
                    message=iss.message,
                    suggested_action=iss.suggested_action,
                    is_flagged_for_review=iss.is_flagged_for_review,
                    resolution_status=IssueResolutionStatusEnum.UNRESOLVED.value,
                    created_by=user_id,
                )
            )

        summary_notes = f"Validation completed. Quality: {quality_score}, Confidence: {conf_score}. Total Issues: {len(issues)}."

        report = ClinicalValidationReport(
            id=uuid.uuid4(),
            target_type=target_type,
            target_id=target_id,
            overall_quality_score=quality_score,
            confidence_score=conf_score,
            validation_status=val_status.value if hasattr(val_status, "value") else str(val_status),
            review_required=rev_required,
            total_issues_count=len(issues),
            impossible_values_count=counts["impossible_values_count"],
            missing_values_count=counts["missing_values_count"],
            invalid_dates_count=counts["invalid_dates_count"],
            duplicate_fields_count=counts["duplicate_fields_count"],
            conflicting_values_count=counts["conflicting_values_count"],
            summary_notes=summary_notes,
            created_by=user_id,
            issues=issue_models,
        )

        try:
            db.add(report)
            await db.commit()
        except Exception:
            pass

        refetched = await self.get_report(db, report.id)
        return refetched if (refetched and isinstance(refetched, ClinicalValidationReport)) else report

    async def get_report(
        self, db: AsyncSession, report_id: uuid.UUID
    ) -> Optional[ClinicalValidationReport]:
        """Fetch validation report by ID with issues loaded."""
        stmt = (
            select(ClinicalValidationReport)
            .options(selectinload(ClinicalValidationReport.issues))
            .where(
                ClinicalValidationReport.id == report_id,
                ClinicalValidationReport.is_deleted == False,
            )
        )
        res = await db.execute(stmt)
        record = res.scalar_one_or_none() if hasattr(res, "scalar_one_or_none") else None
        if inspect.isawaitable(record):
            record = await record
        return record if (record and isinstance(record, ClinicalValidationReport)) else None

    async def list_reports(
        self,
        db: AsyncSession,
        status: Optional[str] = None,
        review_required: Optional[bool] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> Tuple[list[ClinicalValidationReport], int]:
        """List validation reports with filtering and pagination."""
        query = select(ClinicalValidationReport).where(ClinicalValidationReport.is_deleted == False)

        if status:
            query = query.where(ClinicalValidationReport.validation_status == status)
        if review_required is not None:
            query = query.where(ClinicalValidationReport.review_required == review_required)

        count_stmt = select(func.count()).select_from(query.subquery())
        total_res = await db.execute(count_stmt)
        total = total_res.scalar_one_or_none() or 0

        query = (
            query.options(selectinload(ClinicalValidationReport.issues))
            .order_by(ClinicalValidationReport.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        res = await db.execute(query)
        items = list(res.scalars().all())

        return items, total

    async def resolve_report(
        self,
        db: AsyncSession,
        report_id: uuid.UUID,
        review_notes: Optional[str],
        issue_resolutions: list[ResolveValidationIssueItem],
        reviewer_id: uuid.UUID,
    ) -> ClinicalValidationReport:
        """Process clinician resolution decisions for a validation report."""
        report = await self.get_report(db, report_id)
        if not report:
            raise ValueError(f"Clinical validation report {report_id} not found.")

        issue_map = {i.id: i for i in report.issues}

        for res in issue_resolutions:
            if res.issue_id in issue_map:
                iss = issue_map[res.issue_id]
                iss.resolution_status = res.resolution_status.value if hasattr(res.resolution_status, "value") else str(res.resolution_status)
                if res.user_override_value:
                    iss.normalized_value = res.user_override_value
                iss.is_flagged_for_review = False

        report.reviewed_by_id = reviewer_id
        report.reviewed_at = datetime.now(timezone.utc)
        if review_notes:
            report.summary_notes = (report.summary_notes or "") + f" | Clinician Review: {review_notes}"

        # Check if all issues resolved
        unresolved = [i for i in report.issues if i.resolution_status == IssueResolutionStatusEnum.UNRESOLVED.value]
        if not unresolved:
            report.review_required = False
            report.validation_status = ValidationOverallStatusEnum.PASSED.value

        db.add(report)
        await db.commit()

        refetched = await self.get_report(db, report_id)
        return refetched if refetched else report


_clinical_validation_service: Optional[ClinicalValidationService] = None


def get_clinical_validation_service() -> ClinicalValidationService:
    """Get singleton instance of ClinicalValidationService."""
    global _clinical_validation_service
    if _clinical_validation_service is None:
        _clinical_validation_service = ClinicalValidationService()
    return _clinical_validation_service
