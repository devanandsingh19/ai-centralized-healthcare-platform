"""
Missing Values Clinical Validator.

Identifies missing critical or mandatory attributes required for patient safety,
clinical decision-making, or legal documentation completeness.
"""

from __future__ import annotations

from typing import Any

from app.models.ai.clinical_validation import AnomalyTypeEnum, IssueSeverityEnum
from app.services.clinical_validation.base import BaseClinicalValidator, ValidationIssue


class MissingValueValidator(BaseClinicalValidator):
    """Validator for detecting missing mandatory clinical attributes."""

    def validate(self, payload: dict[str, Any]) -> list[ValidationIssue]:
        """Detect missing required fields in clinical payload."""
        issues: list[ValidationIssue] = []
        if not payload:
            issues.append(
                ValidationIssue(
                    anomaly_type=AnomalyTypeEnum.MISSING_VALUE,
                    severity=IssueSeverityEnum.HIGH,
                    field_name="payload",
                    message="Entire medical payload dictionary is null or empty.",
                    suggested_action="Provide valid medical record payload.",
                )
            )
            return issues

        target_type = str(payload.get("target_entity_type") or payload.get("entity_type") or "").upper()
        data = payload.get("mapped_data") or payload.get("data") or payload

        if target_type == "PATIENT" or "first_name" in data or "last_name" in data:
            if not data.get("first_name") and not data.get("last_name"):
                issues.append(
                    ValidationIssue(
                        anomaly_type=AnomalyTypeEnum.MISSING_VALUE,
                        severity=IssueSeverityEnum.HIGH,
                        field_name="patient_name",
                        message="Patient record is missing both first name and last name.",
                        suggested_action="Enter patient demographic name.",
                    )
                )

        if target_type == "DIAGNOSIS" or "diagnosis_text" in data:
            if not data.get("diagnosis_text"):
                issues.append(
                    ValidationIssue(
                        anomaly_type=AnomalyTypeEnum.MISSING_VALUE,
                        severity=IssueSeverityEnum.HIGH,
                        field_name="diagnosis_text",
                        message="Diagnosis record missing descriptive clinical narrative.",
                        suggested_action="Provide diagnosis description.",
                    )
                )

        if target_type == "MEDICATION" or "drug_name" in data:
            if not data.get("drug_name"):
                issues.append(
                    ValidationIssue(
                        anomaly_type=AnomalyTypeEnum.MISSING_VALUE,
                        severity=IssueSeverityEnum.HIGH,
                        field_name="drug_name",
                        message="Medication record missing drug name.",
                        suggested_action="Specify prescribed drug name.",
                    )
                )

        if target_type == "LAB_RESULT" or "test_name" in data:
            if not data.get("test_name"):
                issues.append(
                    ValidationIssue(
                        anomaly_type=AnomalyTypeEnum.MISSING_VALUE,
                        severity=IssueSeverityEnum.HIGH,
                        field_name="test_name",
                        message="Lab result missing laboratory test name.",
                        suggested_action="Provide lab test title.",
                    )
                )

        if target_type == "MEDICAL_DOCUMENT" or "title" in data:
            if not data.get("title"):
                issues.append(
                    ValidationIssue(
                        anomaly_type=AnomalyTypeEnum.MISSING_VALUE,
                        severity=IssueSeverityEnum.HIGH,
                        field_name="title",
                        message="Medical document missing title.",
                        suggested_action="Set document title.",
                    )
                )

        return issues
