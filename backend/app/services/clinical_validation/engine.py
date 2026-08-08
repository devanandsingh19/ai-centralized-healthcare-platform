"""
AI-Assisted Clinical Validation Engine.

Composite orchestrator executing all 5 clinical validation modules,
computing data quality and refined confidence scores, and flagging uncertain values for manual review.
"""

from __future__ import annotations

from typing import Any, Tuple

from app.models.ai.clinical_validation import (
    AnomalyTypeEnum,
    IssueSeverityEnum,
    ValidationOverallStatusEnum,
)
from app.services.clinical_validation.base import ValidationIssue
from app.services.clinical_validation.conflicting_values_validator import ConflictingValueValidator
from app.services.clinical_validation.duplicate_fields_validator import DuplicateFieldValidator
from app.services.clinical_validation.impossible_values_validator import ImpossibleValueValidator
from app.services.clinical_validation.invalid_dates_validator import InvalidDateValidator
from app.services.clinical_validation.missing_values_validator import MissingValueValidator


class AIAssistedValidationEngine:
    """Orchestrator engine for AI-assisted clinical data validation."""

    def __init__(self) -> None:
        self.validators = [
            ImpossibleValueValidator(),
            MissingValueValidator(),
            InvalidDateValidator(),
            DuplicateFieldValidator(),
            ConflictingValueValidator(),
        ]

    def validate_payload(
        self, payload: dict[str, Any]
    ) -> Tuple[list[ValidationIssue], float, float, ValidationOverallStatusEnum, bool, dict[str, int]]:
        """
        Run full validation suite on data payload.

        Returns:
            Tuple of:
            - List of ValidationIssue items
            - overall_quality_score (float 0.0 .. 1.0)
            - confidence_score (float 0.0 .. 1.0)
            - validation_status (ValidationOverallStatusEnum)
            - review_required (bool)
            - anomaly_counts (dict of counts by anomaly type)
        """
        all_issues: list[ValidationIssue] = []

        # Run all 5 validators
        for val in self.validators:
            issues = val.validate(payload)
            all_issues.extend(issues)

        # Count anomalies by type
        counts = {
            "impossible_values_count": 0,
            "missing_values_count": 0,
            "invalid_dates_count": 0,
            "duplicate_fields_count": 0,
            "conflicting_values_count": 0,
        }

        high_severity_count = 0
        medium_severity_count = 0
        low_severity_count = 0

        for issue in all_issues:
            if issue.anomaly_type == AnomalyTypeEnum.IMPOSSIBLE_VALUE:
                counts["impossible_values_count"] += 1
            elif issue.anomaly_type == AnomalyTypeEnum.MISSING_VALUE:
                counts["missing_values_count"] += 1
            elif issue.anomaly_type == AnomalyTypeEnum.INVALID_DATE:
                counts["invalid_dates_count"] += 1
            elif issue.anomaly_type == AnomalyTypeEnum.DUPLICATE_FIELD:
                counts["duplicate_fields_count"] += 1
            elif issue.anomaly_type == AnomalyTypeEnum.CONFLICTING_VALUES:
                counts["conflicting_values_count"] += 1

            if issue.severity == IssueSeverityEnum.HIGH:
                high_severity_count += 1
            elif issue.severity == IssueSeverityEnum.MEDIUM:
                medium_severity_count += 1
            elif issue.severity == IssueSeverityEnum.LOW:
                low_severity_count += 1

        # Compute Quality Score & Refined Confidence Score
        penalty = (high_severity_count * 0.25) + (medium_severity_count * 0.10) + (low_severity_count * 0.03)
        quality_score = max(0.0, round(1.0 - penalty, 2))
        confidence_score = max(0.0, round(1.0 - (penalty * 0.8), 2))

        # Determine overall validation status & review requirement
        if high_severity_count >= 2:
            status = ValidationOverallStatusEnum.FAILED
            review_required = True
        elif high_severity_count == 1 or medium_severity_count > 0:
            status = ValidationOverallStatusEnum.NEEDS_MANUAL_REVIEW
            review_required = True
        elif low_severity_count > 0:
            status = ValidationOverallStatusEnum.WARNING
            review_required = True
        else:
            status = ValidationOverallStatusEnum.PASSED
            review_required = False

        return all_issues, quality_score, confidence_score, status, review_required, counts
