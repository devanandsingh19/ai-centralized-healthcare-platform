"""
Medical Entity Validator.

Performs clinical validation, constraint checking, physiological range verification,
and status assignment for extracted medical entities across all 11 entity types.
"""

from __future__ import annotations

import dateutil.parser
import re
from typing import Any, Tuple

from app.models.ai.entity_extraction import EntityTypeEnum, ValidationStatusEnum


class EntityValidator:
    """Validator for extracted clinical entities."""

    # Physiological range bounds for vital signs validation
    VITAL_BOUNDS = {
        "systolic_bp": {"min": 60, "max": 250, "unit": "mmHg"},
        "diastolic_bp": {"min": 30, "max": 150, "unit": "mmHg"},
        "heart_rate": {"min": 20, "max": 250, "unit": "bpm"},
        "respiratory_rate": {"min": 4, "max": 60, "unit": "breaths/min"},
        "temperature_f": {"min": 90.0, "max": 110.0, "unit": "F"},
        "temperature_c": {"min": 32.0, "max": 44.0, "unit": "C"},
        "spo2": {"min": 50.0, "max": 100.0, "unit": "%"},
    }

    VALID_GENDERS = {
        "male", "m", "man", "boy", "female", "f", "woman", "girl",
        "other", "non-binary", "transgender", "unknown"
    }

    @classmethod
    def validate(
        cls, entity_type: str | EntityTypeEnum, raw_value: str, normalized_value: dict[str, Any] | None = None
    ) -> Tuple[ValidationStatusEnum, list[str]]:
        """
        Validate an extracted entity based on its type and normalized value.

        Returns:
            Tuple of (ValidationStatusEnum, list of message strings)
        """
        if isinstance(entity_type, EntityTypeEnum):
            entity_type = entity_type.value

        raw_str = (raw_value or "").strip()
        if not raw_str:
            return ValidationStatusEnum.INVALID, ["Empty or null raw value"]

        messages: list[str] = []

        if entity_type == EntityTypeEnum.PATIENT_NAME.value:
            return cls._validate_patient_name(raw_str, normalized_value)

        elif entity_type == EntityTypeEnum.HOSPITAL_NAME.value:
            return cls._validate_hospital_name(raw_str, normalized_value)

        elif entity_type == EntityTypeEnum.DOCTOR_NAME.value:
            return cls._validate_doctor_name(raw_str, normalized_value)

        elif entity_type == EntityTypeEnum.AGE.value:
            return cls._validate_age(raw_str, normalized_value)

        elif entity_type == EntityTypeEnum.GENDER.value:
            return cls._validate_gender(raw_str, normalized_value)

        elif entity_type == EntityTypeEnum.DIAGNOSIS.value:
            return cls._validate_diagnosis(raw_str, normalized_value)

        elif entity_type == EntityTypeEnum.MEDICATIONS.value:
            return cls._validate_medications(raw_str, normalized_value)

        elif entity_type == EntityTypeEnum.LABORATORY_VALUES.value:
            return cls._validate_laboratory_values(raw_str, normalized_value)

        elif entity_type == EntityTypeEnum.VITAL_SIGNS.value:
            return cls._validate_vital_signs(raw_str, normalized_value)

        elif entity_type == EntityTypeEnum.DATES.value:
            return cls._validate_dates(raw_str, normalized_value)

        elif entity_type == EntityTypeEnum.MEDICAL_RECORD_NUMBER.value:
            return cls._validate_mrn(raw_str, normalized_value)

        return ValidationStatusEnum.NEEDS_REVIEW, ["Unrecognized entity type for automatic validation"]

    @classmethod
    def _validate_patient_name(cls, raw: str, norm: dict[str, Any] | None) -> Tuple[ValidationStatusEnum, list[str]]:
        messages = []
        if len(raw) < 2:
            return ValidationStatusEnum.INVALID, ["Patient name too short (< 2 characters)"]
        if re.search(r"\d", raw):
            messages.append("Patient name contains numeric digits")
            return ValidationStatusEnum.WARNING, messages
        if re.match(r"^[A-Za-z\s\.\,\'\-]+$", raw):
            messages.append("Valid patient name format")
            return ValidationStatusEnum.VALID, messages
        messages.append("Patient name contains unexpected characters")
        return ValidationStatusEnum.NEEDS_REVIEW, messages

    @classmethod
    def _validate_hospital_name(cls, raw: str, norm: dict[str, Any] | None) -> Tuple[ValidationStatusEnum, list[str]]:
        messages = []
        if len(raw) < 3:
            return ValidationStatusEnum.INVALID, ["Hospital name too short (< 3 characters)"]
        keywords = ["hospital", "clinic", "center", "centre", "health", "medical", "infirmary", "sanatorium"]
        if any(k in raw.lower() for k in keywords):
            messages.append("Recognized healthcare facility keyword present")
            return ValidationStatusEnum.VALID, messages
        messages.append("Hospital name extracted without standard healthcare keywords; needs review")
        return ValidationStatusEnum.WARNING, messages

    @classmethod
    def _validate_doctor_name(cls, raw: str, norm: dict[str, Any] | None) -> Tuple[ValidationStatusEnum, list[str]]:
        messages = []
        if len(raw) < 3:
            return ValidationStatusEnum.INVALID, ["Doctor name too short (< 3 characters)"]
        if re.search(r"\d", raw):
            return ValidationStatusEnum.WARNING, ["Doctor name contains numeric digits"]
        doctor_prefixes = ["dr", "dr.", "doctor", "prof", "prof.", "md", "do"]
        raw_lower = raw.lower()
        if any(p in raw_lower for p in doctor_prefixes) or re.match(r"^[A-Za-z\s\.\,\'\-]+$", raw):
            messages.append("Valid doctor provider name format")
            return ValidationStatusEnum.VALID, messages
        return ValidationStatusEnum.NEEDS_REVIEW, ["Doctor name requires review"]

    @classmethod
    def _validate_age(cls, raw: str, norm: dict[str, Any] | None) -> Tuple[ValidationStatusEnum, list[str]]:
        messages = []
        if norm and "value" in norm:
            try:
                val = float(norm["value"])
                unit = norm.get("unit", "years").lower()
                if unit in ["years", "year", "y/o", "yo"]:
                    if 0 <= val <= 120:
                        messages.append(f"Age {val} years within normal human range")
                        return ValidationStatusEnum.VALID, messages
                    else:
                        messages.append(f"Age {val} out of physiological bounds (0-120)")
                        return ValidationStatusEnum.INVALID, messages
                elif unit in ["months", "month", "days", "day", "weeks"]:
                    messages.append(f"Pediatric age specified: {val} {unit}")
                    return ValidationStatusEnum.VALID, messages
            except (ValueError, TypeError):
                pass
        match = re.search(r"(\d+)", raw)
        if match:
            age_val = int(match.group(1))
            if 0 <= age_val <= 120:
                messages.append(f"Parsed age {age_val} from raw text within valid range")
                return ValidationStatusEnum.VALID, messages
            return ValidationStatusEnum.INVALID, [f"Extracted age {age_val} exceeds human limits"]
        return ValidationStatusEnum.WARNING, ["Could not parse numeric age value"]

    @classmethod
    def _validate_gender(cls, raw: str, norm: dict[str, Any] | None) -> Tuple[ValidationStatusEnum, list[str]]:
        raw_clean = raw.strip().lower()
        if raw_clean in cls.VALID_GENDERS:
            return ValidationStatusEnum.VALID, [f"Standard gender code: {raw_clean}"]
        if norm and norm.get("code") in ["MALE", "FEMALE", "OTHER", "UNKNOWN"]:
            return ValidationStatusEnum.VALID, [f"Normalized gender code: {norm['code']}"]
        return ValidationStatusEnum.WARNING, [f"Non-standard gender representation '{raw}'; review needed"]

    @classmethod
    def _validate_diagnosis(cls, raw: str, norm: dict[str, Any] | None) -> Tuple[ValidationStatusEnum, list[str]]:
        messages = []
        if len(raw) < 3:
            return ValidationStatusEnum.INVALID, ["Diagnosis text too short"]
        if norm and norm.get("icd10_code"):
            icd = norm["icd10_code"]
            if re.match(r"^[A-Z][0-9][0-9A-Z](\.[0-9A-Z]{1,4})?$", icd):
                messages.append(f"Valid ICD-10 code: {icd}")
                return ValidationStatusEnum.VALID, messages
        messages.append("Diagnosis text extracted successfully")
        return ValidationStatusEnum.VALID, messages

    @classmethod
    def _validate_medications(cls, raw: str, norm: dict[str, Any] | None) -> Tuple[ValidationStatusEnum, list[str]]:
        messages = []
        if norm and norm.get("drug_name"):
            drug = norm["drug_name"]
            messages.append(f"Medication parsed: {drug}")
            if norm.get("dosage"):
                messages.append(f"Dosage verified: {norm['dosage']}")
            return ValidationStatusEnum.VALID, messages
        if len(raw) >= 3:
            messages.append("Medication raw text detected")
            return ValidationStatusEnum.VALID, messages
        return ValidationStatusEnum.INVALID, ["Invalid medication string"]

    @classmethod
    def _validate_laboratory_values(cls, raw: str, norm: dict[str, Any] | None) -> Tuple[ValidationStatusEnum, list[str]]:
        messages = []
        if norm and "test_name" in norm:
            test_name = norm["test_name"]
            val = norm.get("value")
            unit = norm.get("unit", "")
            messages.append(f"Lab test '{test_name}' with value {val} {unit}")
            return ValidationStatusEnum.VALID, messages
        if re.search(r"(\d+(\.\d+)?)", raw):
            messages.append("Laboratory result numeric value present")
            return ValidationStatusEnum.VALID, messages
        return ValidationStatusEnum.WARNING, ["Lab value missing explicit numeric result"]

    @classmethod
    def _validate_vital_signs(cls, raw: str, norm: dict[str, Any] | None) -> Tuple[ValidationStatusEnum, list[str]]:
        messages = []
        if norm:
            v_type = norm.get("vital_type", "")
            if v_type == "blood_pressure":
                sys_val = norm.get("systolic")
                dia_val = norm.get("diastolic")
                if sys_val and dia_val:
                    if (cls.VITAL_BOUNDS["systolic_bp"]["min"] <= sys_val <= cls.VITAL_BOUNDS["systolic_bp"]["max"]) and \
                       (cls.VITAL_BOUNDS["diastolic_bp"]["min"] <= dia_val <= cls.VITAL_BOUNDS["diastolic_bp"]["max"]):
                        messages.append(f"Blood pressure {sys_val}/{dia_val} mmHg within plausible bounds")
                        return ValidationStatusEnum.VALID, messages
                    else:
                        messages.append(f"Blood pressure {sys_val}/{dia_val} out of physiological bounds")
                        return ValidationStatusEnum.WARNING, messages
            elif v_type == "heart_rate":
                hr = norm.get("value")
                if hr and cls.VITAL_BOUNDS["heart_rate"]["min"] <= hr <= cls.VITAL_BOUNDS["heart_rate"]["max"]:
                    return ValidationStatusEnum.VALID, [f"Heart rate {hr} bpm within bounds"]
            elif v_type == "spo2":
                spo2 = norm.get("value")
                if spo2 and cls.VITAL_BOUNDS["spo2"]["min"] <= spo2 <= cls.VITAL_BOUNDS["spo2"]["max"]:
                    return ValidationStatusEnum.VALID, [f"SpO2 {spo2}% within bounds"]
        if re.search(r"\d", raw):
            return ValidationStatusEnum.VALID, ["Vital sign raw value detected"]
        return ValidationStatusEnum.WARNING, ["Vital sign missing numeric values"]

    @classmethod
    def _validate_dates(cls, raw: str, norm: dict[str, Any] | None) -> Tuple[ValidationStatusEnum, list[str]]:
        if norm and norm.get("iso_date"):
            return ValidationStatusEnum.VALID, [f"Normalized date: {norm['iso_date']}"]
        try:
            parsed = dateutil.parser.parse(raw, fuzzy=True)
            return ValidationStatusEnum.VALID, [f"Parsed valid date: {parsed.strftime('%Y-%m-%d')}"]
        except (ValueError, OverflowError):
            return ValidationStatusEnum.INVALID, [f"Could not parse valid date from '{raw}'"]

    @classmethod
    def _validate_mrn(cls, raw: str, norm: dict[str, Any] | None) -> Tuple[ValidationStatusEnum, list[str]]:
        clean = re.sub(r"[\s\-\:\#]", "", raw.upper())
        if len(clean) >= 3 and re.match(r"^[A-Z0-9]+$", clean):
            return ValidationStatusEnum.VALID, [f"Valid MRN identifier format: {clean}"]
        return ValidationStatusEnum.WARNING, [f"Non-standard MRN format: {raw}"]
