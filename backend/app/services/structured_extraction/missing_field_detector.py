"""
Missing Field Detector.

Scans mapped healthcare domain records across 7 entity schemas to identify missing
mandatory, recommended, or clinical attributes with assigned severity levels.
"""

from __future__ import annotations

from typing import Any

from app.models.ai.structured_extraction import MissingFieldSeverityEnum, TargetEntityTypeEnum


class MissingFieldDetector:
    """Detector for identifying missing healthcare attributes."""

    @classmethod
    def detect_missing_fields(
        cls, target_entity_type: str | TargetEntityTypeEnum, data: dict[str, Any]
    ) -> list[dict[str, Any]]:
        """
        Scan a mapped entity record dict for missing fields.

        Returns:
            List of missing field report dicts containing:
            field_name, target_entity, severity, message, suggested_action.
        """
        if isinstance(target_entity_type, TargetEntityTypeEnum):
            target_entity_type = target_entity_type.value

        missing: list[dict[str, Any]] = []

        if target_entity_type == TargetEntityTypeEnum.PATIENT.value:
            if not data.get("first_name"):
                missing.append({
                    "field_name": "first_name",
                    "target_entity": target_entity_type,
                    "severity": MissingFieldSeverityEnum.CRITICAL.value,
                    "message": "Patient first name missing",
                    "suggested_action": "Enter patient first name during review",
                })
            if not data.get("last_name"):
                missing.append({
                    "field_name": "last_name",
                    "target_entity": target_entity_type,
                    "severity": MissingFieldSeverityEnum.CRITICAL.value,
                    "message": "Patient last name missing",
                    "suggested_action": "Enter patient last name during review",
                })
            if not data.get("date_of_birth"):
                missing.append({
                    "field_name": "date_of_birth",
                    "target_entity": target_entity_type,
                    "severity": MissingFieldSeverityEnum.WARNING.value,
                    "message": "Date of birth not detected",
                    "suggested_action": "Verify patient DOB for Master Patient Index matching",
                })
            if not data.get("gender") or data.get("gender") == "unknown":
                missing.append({
                    "field_name": "gender",
                    "target_entity": target_entity_type,
                    "severity": MissingFieldSeverityEnum.WARNING.value,
                    "message": "Gender attribute unknown or unassigned",
                    "suggested_action": "Specify gender code",
                })
            if not data.get("mrn"):
                missing.append({
                    "field_name": "mrn",
                    "target_entity": target_entity_type,
                    "severity": MissingFieldSeverityEnum.INFO.value,
                    "message": "Medical Record Number (MRN) missing",
                    "suggested_action": "Link existing patient MRN if available",
                })

        elif target_entity_type == TargetEntityTypeEnum.ENCOUNTER.value:
            if not data.get("encounter_type"):
                missing.append({
                    "field_name": "encounter_type",
                    "target_entity": target_entity_type,
                    "severity": MissingFieldSeverityEnum.WARNING.value,
                    "message": "Encounter class/type missing",
                    "suggested_action": "Select encounter type (outpatient, inpatient, ER)",
                })
            if not data.get("start_time"):
                missing.append({
                    "field_name": "start_time",
                    "target_entity": target_entity_type,
                    "severity": MissingFieldSeverityEnum.INFO.value,
                    "message": "Encounter start timestamp missing",
                    "suggested_action": "Set visit start date/time",
                })

        elif target_entity_type == TargetEntityTypeEnum.DIAGNOSIS.value:
            if not data.get("diagnosis_text"):
                missing.append({
                    "field_name": "diagnosis_text",
                    "target_entity": target_entity_type,
                    "severity": MissingFieldSeverityEnum.CRITICAL.value,
                    "message": "Diagnosis clinical description missing",
                    "suggested_action": "Enter diagnosis narrative",
                })
            if not data.get("icd10_code"):
                missing.append({
                    "field_name": "icd10_code",
                    "target_entity": target_entity_type,
                    "severity": MissingFieldSeverityEnum.WARNING.value,
                    "message": "Diagnosis missing standard ICD-10 code",
                    "suggested_action": "Map to appropriate ICD-10 diagnostic code",
                })

        elif target_entity_type == TargetEntityTypeEnum.MEDICATION.value:
            if not data.get("drug_name"):
                missing.append({
                    "field_name": "drug_name",
                    "target_entity": target_entity_type,
                    "severity": MissingFieldSeverityEnum.CRITICAL.value,
                    "message": "Medication drug name missing",
                    "suggested_action": "Enter prescribed drug name",
                })
            if not data.get("dosage"):
                missing.append({
                    "field_name": "dosage",
                    "target_entity": target_entity_type,
                    "severity": MissingFieldSeverityEnum.WARNING.value,
                    "message": "Medication strength/dosage missing",
                    "suggested_action": "Specify dose e.g., 500mg",
                })

        elif target_entity_type == TargetEntityTypeEnum.LAB_RESULT.value:
            if not data.get("test_name"):
                missing.append({
                    "field_name": "test_name",
                    "target_entity": target_entity_type,
                    "severity": MissingFieldSeverityEnum.CRITICAL.value,
                    "message": "Laboratory test name missing",
                    "suggested_action": "Enter lab test name",
                })
            if data.get("result_value") is None:
                missing.append({
                    "field_name": "result_value",
                    "target_entity": target_entity_type,
                    "severity": MissingFieldSeverityEnum.WARNING.value,
                    "message": "Numeric lab result value missing",
                    "suggested_action": "Provide numeric lab value",
                })
            if not data.get("unit"):
                missing.append({
                    "field_name": "unit",
                    "target_entity": target_entity_type,
                    "severity": MissingFieldSeverityEnum.WARNING.value,
                    "message": "Unit of measure missing for lab result",
                    "suggested_action": "Specify result unit e.g. mg/dL, %",
                })

        elif target_entity_type == TargetEntityTypeEnum.OBSERVATION.value:
            if not data.get("observation_type"):
                missing.append({
                    "field_name": "observation_type",
                    "target_entity": target_entity_type,
                    "severity": MissingFieldSeverityEnum.CRITICAL.value,
                    "message": "Observation type missing",
                    "suggested_action": "Select vital sign or observation category",
                })
            if data.get("value") is None and not (data.get("systolic") and data.get("diastolic")):
                missing.append({
                    "field_name": "value",
                    "target_entity": target_entity_type,
                    "severity": MissingFieldSeverityEnum.WARNING.value,
                    "message": "Observation numeric measurement missing",
                    "suggested_action": "Enter observation measurement value",
                })

        elif target_entity_type == TargetEntityTypeEnum.MEDICAL_DOCUMENT.value:
            if not data.get("title"):
                missing.append({
                    "field_name": "title",
                    "target_entity": target_entity_type,
                    "severity": MissingFieldSeverityEnum.CRITICAL.value,
                    "message": "Medical document title missing",
                    "suggested_action": "Provide document title",
                })
            if not data.get("document_date"):
                missing.append({
                    "field_name": "document_date",
                    "target_entity": target_entity_type,
                    "severity": MissingFieldSeverityEnum.WARNING.value,
                    "message": "Document creation or encounter date missing",
                    "suggested_action": "Set document date",
                })

        return missing
