"""
Impossible Values Clinical Validator.

Detects non-physiological bounds, out-of-range clinical measurements,
impossible lab values, and invalid physical bounds.
"""

from __future__ import annotations

import re
from typing import Any

from app.models.ai.clinical_validation import AnomalyTypeEnum, IssueSeverityEnum
from app.services.clinical_validation.base import BaseClinicalValidator, ValidationIssue


class ImpossibleValueValidator(BaseClinicalValidator):
    """Validator for detecting non-physiological or impossible clinical values."""

    def validate(self, payload: dict[str, Any]) -> list[ValidationIssue]:
        """Detect impossible physiological values in medical payload."""
        issues: list[ValidationIssue] = []
        if not payload:
            return issues

        # Flatten nested data if present
        flat_data = self._flatten_payload(payload)

        # 1. Validate Age bounds
        if "age" in flat_data or "date_of_birth" in flat_data:
            age_val = flat_data.get("age") or flat_data.get("value")
            if isinstance(age_val, (int, float)):
                if age_val < 0 or age_val > 120:
                    issues.append(
                        ValidationIssue(
                            anomaly_type=AnomalyTypeEnum.IMPOSSIBLE_VALUE,
                            severity=IssueSeverityEnum.HIGH,
                            field_name="age",
                            raw_value=str(age_val),
                            message=f"Age value {age_val} exceeds human physiological limits (0 - 120 years).",
                            suggested_action="Verify patient date of birth and age input.",
                        )
                    )

        # 2. Validate Blood Pressure
        sys_bp = flat_data.get("systolic") or flat_data.get("systolic_bp")
        dia_bp = flat_data.get("diastolic") or flat_data.get("diastolic_bp")

        if isinstance(sys_bp, (int, float)):
            if sys_bp < 50 or sys_bp > 260:
                issues.append(
                    ValidationIssue(
                        anomaly_type=AnomalyTypeEnum.IMPOSSIBLE_VALUE,
                        severity=IssueSeverityEnum.HIGH,
                        field_name="systolic_bp",
                        raw_value=str(sys_bp),
                        message=f"Systolic blood pressure {sys_bp} mmHg is outside viable physiological bounds (50 - 260 mmHg).",
                        suggested_action="Check vital sign monitor output for blood pressure artifact.",
                    )
                )

        if isinstance(dia_bp, (int, float)):
            if dia_bp < 30 or dia_bp > 160:
                issues.append(
                    ValidationIssue(
                        anomaly_type=AnomalyTypeEnum.IMPOSSIBLE_VALUE,
                        severity=IssueSeverityEnum.HIGH,
                        field_name="diastolic_bp",
                        raw_value=str(dia_bp),
                        message=f"Diastolic blood pressure {dia_bp} mmHg is outside viable physiological bounds (30 - 160 mmHg).",
                        suggested_action="Verify diastolic measurement.",
                    )
                )

        # 3. Validate Heart Rate
        hr = flat_data.get("heart_rate") or flat_data.get("hr") or (flat_data.get("value") if flat_data.get("observation_type") == "heart_rate" else None)
        if isinstance(hr, (int, float)):
            if hr < 20 or hr > 250:
                issues.append(
                    ValidationIssue(
                        anomaly_type=AnomalyTypeEnum.IMPOSSIBLE_VALUE,
                        severity=IssueSeverityEnum.HIGH,
                        field_name="heart_rate",
                        raw_value=str(hr),
                        message=f"Heart rate {hr} bpm is non-viable (20 - 250 bpm bounds).",
                        suggested_action="Verify pulse reading or ECG trace.",
                    )
                )

        # 4. Validate Temperature
        temp = flat_data.get("temperature") or flat_data.get("temp") or (flat_data.get("value") if flat_data.get("observation_type") == "temperature" else None)
        unit = str(flat_data.get("unit") or "F").upper()
        if isinstance(temp, (int, float)):
            if "C" in unit:
                if temp < 28.0 or temp > 45.0:
                    issues.append(
                        ValidationIssue(
                            anomaly_type=AnomalyTypeEnum.IMPOSSIBLE_VALUE,
                            severity=IssueSeverityEnum.HIGH,
                            field_name="temperature",
                            raw_value=f"{temp} °C",
                            message=f"Body temperature {temp} °C is outside physiological survival limits (28.0 - 45.0 °C).",
                            suggested_action="Re-measure body temperature.",
                        )
                    )
            else:
                if temp < 85.0 or temp > 113.0:
                    issues.append(
                        ValidationIssue(
                            anomaly_type=AnomalyTypeEnum.IMPOSSIBLE_VALUE,
                            severity=IssueSeverityEnum.HIGH,
                            field_name="temperature",
                            raw_value=f"{temp} °F",
                            message=f"Body temperature {temp} °F is outside physiological survival limits (85.0 - 113.0 °F).",
                            suggested_action="Re-measure body temperature.",
                        )
                    )

        # 5. Validate SpO2
        spo2 = flat_data.get("spo2") or (flat_data.get("value") if flat_data.get("observation_type") == "spo2" else None)
        if isinstance(spo2, (int, float)):
            if spo2 < 40 or spo2 > 100:
                issues.append(
                    ValidationIssue(
                        anomaly_type=AnomalyTypeEnum.IMPOSSIBLE_VALUE,
                        severity=IssueSeverityEnum.HIGH,
                        field_name="spo2",
                        raw_value=f"{spo2}%",
                        message=f"Oxygen saturation (SpO2) {spo2}% is invalid (range 40% - 100%).",
                        suggested_action="Check pulse oximeter probe.",
                    )
                )

        # 6. Validate Laboratory Result Values
        lab_val = flat_data.get("result_value") or flat_data.get("lab_value")
        if isinstance(lab_val, (int, float)) and lab_val < 0:
            issues.append(
                ValidationIssue(
                    anomaly_type=AnomalyTypeEnum.IMPOSSIBLE_VALUE,
                    severity=IssueSeverityEnum.HIGH,
                    field_name="result_value",
                    raw_value=str(lab_val),
                    message=f"Laboratory result value {lab_val} cannot be negative.",
                    suggested_action="Correct negative lab value input.",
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
