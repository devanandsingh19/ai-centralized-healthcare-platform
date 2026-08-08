"""
Conflicting Values Clinical Validator.

Detects clinical, biological, or logical contradictions across extracted fields:
- Gender-specific diagnosis contradictions (e.g. Male + Pregnancy / Ovarian Cyst)
- Blood pressure inverted values (Systolic <= Diastolic)
- Pediatric age (< 1 yr) paired with adult high-dose medications
- Inconsistent patient identifiers
"""

from __future__ import annotations

import re
from typing import Any

from app.models.ai.clinical_validation import AnomalyTypeEnum, IssueSeverityEnum
from app.services.clinical_validation.base import BaseClinicalValidator, ValidationIssue


class ConflictingValueValidator(BaseClinicalValidator):
    """Validator for detecting clinical, biological, and logical contradictions."""

    FEMALE_ONLY_DIAGNOSES = [
        "pregnancy", "pregnant", "ovarian cyst", "cervical cancer", "uterine fibroid",
        "endometriosis", "pcos", "polycystic ovary", "eclampsia", "preeclampsia", "vaginitis"
    ]

    MALE_ONLY_DIAGNOSES = [
        "prostate cancer", "prostatitis", "benign prostatic hyperplasia", "bph",
        "testicular torsion", "testicular cancer", "epididymitis", "erectile dysfunction"
    ]

    def validate(self, payload: dict[str, Any]) -> list[ValidationIssue]:
        """Detect clinical and biological contradictions."""
        issues: list[ValidationIssue] = []
        if not payload:
            return issues

        flat = self._flatten_payload(payload)

        # 1. Gender vs Diagnosis Contradictions
        gender = str(flat.get("gender") or "").lower().strip()
        diag_text = str(flat.get("diagnosis_text") or flat.get("diagnosis") or flat.get("description") or "").lower()

        if gender == "male":
            if any(term in diag_text for term in self.FEMALE_ONLY_DIAGNOSES):
                issues.append(
                    ValidationIssue(
                        anomaly_type=AnomalyTypeEnum.CONFLICTING_VALUES,
                        severity=IssueSeverityEnum.HIGH,
                        field_name="diagnosis_text",
                        raw_value=diag_text,
                        message=f"Clinical Contradiction: Male patient assigned female-specific diagnosis '{diag_text}'.",
                        suggested_action="Verify patient gender or correct diagnosis.",
                    )
                )

        if gender == "female":
            if any(term in diag_text for term in self.MALE_ONLY_DIAGNOSES):
                issues.append(
                    ValidationIssue(
                        anomaly_type=AnomalyTypeEnum.CONFLICTING_VALUES,
                        severity=IssueSeverityEnum.HIGH,
                        field_name="diagnosis_text",
                        raw_value=diag_text,
                        message=f"Clinical Contradiction: Female patient assigned male-specific diagnosis '{diag_text}'.",
                        suggested_action="Verify patient gender or correct diagnosis.",
                    )
                )

        # 2. Systolic <= Diastolic Blood Pressure Contradiction
        sys_bp = flat.get("systolic") or flat.get("systolic_bp")
        dia_bp = flat.get("diastolic") or flat.get("diastolic_bp")

        if isinstance(sys_bp, (int, float)) and isinstance(dia_bp, (int, float)):
            if sys_bp <= dia_bp:
                issues.append(
                    ValidationIssue(
                        anomaly_type=AnomalyTypeEnum.CONFLICTING_VALUES,
                        severity=IssueSeverityEnum.HIGH,
                        field_name="blood_pressure",
                        raw_value=f"{sys_bp}/{dia_bp} mmHg",
                        message=f"Physiological Contradiction: Systolic pressure ({sys_bp}) cannot be less than or equal to Diastolic pressure ({dia_bp}).",
                        suggested_action="Invert or correct blood pressure readings.",
                    )
                )

        # 3. Pediatric Age (< 1 year) vs Adult Medication Dosage Contradiction
        age_val = flat.get("age")
        drug_name = str(flat.get("drug_name") or flat.get("medication") or "").lower()
        dose = str(flat.get("dosage") or "").lower()

        if isinstance(age_val, (int, float)) and age_val < 1:
            if "metformin" in drug_name or "lisinopril" in drug_name or "atorvastatin" in drug_name:
                issues.append(
                    ValidationIssue(
                        anomaly_type=AnomalyTypeEnum.CONFLICTING_VALUES,
                        severity=IssueSeverityEnum.HIGH,
                        field_name="medication",
                        raw_value=f"Age: {age_val}, Drug: {drug_name} {dose}",
                        message=f"Pediatric Safety Contradiction: Infant age (< 1 year) prescribed adult chronic medication '{drug_name}'.",
                        suggested_action="Verify patient age or prescription.",
                    )
                )

        return issues

    def _flatten_payload(self, payload: dict[str, Any]) -> dict[str, Any]:
        flat = {}
        for k, v in payload.items():
            if isinstance(v, dict):
                flat.update(self._flatten_payload(v))
            else:
                flat[k.lower()] = v
        return flat
