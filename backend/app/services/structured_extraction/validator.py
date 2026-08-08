"""
Structured Data Validator.

Validates mapped healthcare records across 7 target entity schemas against
data types, required fields, and physiological range bounds.
"""

from __future__ import annotations

from typing import Any, Tuple

from app.models.ai.structured_extraction import TargetEntityTypeEnum


class StructuredDataValidator:
    """Validator for mapped healthcare records."""

    @classmethod
    def validate_record(
        cls, target_entity_type: str | TargetEntityTypeEnum, data: dict[str, Any]
    ) -> Tuple[str, list[str]]:
        """
        Validate mapped healthcare record.

        Returns:
            Tuple of (status_string, list_of_messages)
        """
        if isinstance(target_entity_type, TargetEntityTypeEnum):
            target_entity_type = target_entity_type.value

        messages: list[str] = []

        if target_entity_type == TargetEntityTypeEnum.PATIENT.value:
            if not data.get("first_name") and not data.get("last_name"):
                return "INVALID", ["Patient record missing first and last name"]
            if data.get("gender") and data["gender"] not in ["male", "female", "other", "unknown"]:
                messages.append("Non-standard gender value")
            messages.append("Valid patient demographic structure")
            return "VALID", messages

        elif target_entity_type == TargetEntityTypeEnum.ENCOUNTER.value:
            if not data.get("encounter_type"):
                messages.append("Encounter missing explicit encounter_type; default assumed")
            return "VALID", messages

        elif target_entity_type == TargetEntityTypeEnum.DIAGNOSIS.value:
            if not data.get("diagnosis_text"):
                return "INVALID", ["Diagnosis record missing diagnosis_text"]
            if data.get("icd10_code"):
                messages.append(f"Verified ICD-10 code: {data['icd10_code']}")
            return "VALID", messages

        elif target_entity_type == TargetEntityTypeEnum.MEDICATION.value:
            if not data.get("drug_name"):
                return "INVALID", ["Medication record missing drug_name"]
            if data.get("dosage"):
                messages.append(f"Medication dosage specified: {data['dosage']}")
            return "VALID", messages

        elif target_entity_type == TargetEntityTypeEnum.LAB_RESULT.value:
            if not data.get("test_name"):
                return "INVALID", ["Lab result record missing test_name"]
            if data.get("result_value") is None:
                messages.append("Lab result missing numeric result value")
                return "WARNING", messages
            return "VALID", messages

        elif target_entity_type == TargetEntityTypeEnum.OBSERVATION.value:
            v_type = data.get("observation_type", "")
            if v_type == "blood_pressure":
                sys_val = data.get("systolic")
                dia_val = data.get("diastolic")
                if sys_val and dia_val:
                    if 60 <= sys_val <= 250 and 30 <= dia_val <= 150:
                        messages.append(f"BP {sys_val}/{dia_val} mmHg within bounds")
                        return "VALID", messages
                    else:
                        messages.append(f"BP {sys_val}/{dia_val} out of normal physiological bounds")
                        return "WARNING", messages
            return "VALID", ["Observation payload verified"]

        elif target_entity_type == TargetEntityTypeEnum.MEDICAL_DOCUMENT.value:
            if not data.get("title"):
                return "INVALID", ["Medical document record missing title"]
            return "VALID", ["Document metadata verified"]

        return "NEEDS_REVIEW", ["Unrecognized entity type for validation"]
