"""
Medical Entity Normalizer.

Standardizes raw extracted entity strings into canonical, structured JSON payloads
across all 11 required entity categories.
"""

from __future__ import annotations

import dateutil.parser
import re
from typing import Any

from app.models.ai.entity_extraction import EntityTypeEnum


class EntityNormalizer:
    """Normalizer for transforming raw extracted text into canonical structured data."""

    @classmethod
    def normalize(cls, entity_type: str | EntityTypeEnum, raw_value: str) -> dict[str, Any]:
        """
        Normalize a raw extracted entity string into structured JSON dict.

        Returns:
            dict containing structured normalized entity parameters.
        """
        if isinstance(entity_type, EntityTypeEnum):
            entity_type = entity_type.value

        raw = (raw_value or "").strip()
        if not raw:
            return {"raw": raw, "error": "empty_value"}

        if entity_type == EntityTypeEnum.PATIENT_NAME.value:
            return cls._normalize_patient_name(raw)

        elif entity_type == EntityTypeEnum.HOSPITAL_NAME.value:
            return cls._normalize_hospital_name(raw)

        elif entity_type == EntityTypeEnum.DOCTOR_NAME.value:
            return cls._normalize_doctor_name(raw)

        elif entity_type == EntityTypeEnum.AGE.value:
            return cls._normalize_age(raw)

        elif entity_type == EntityTypeEnum.GENDER.value:
            return cls._normalize_gender(raw)

        elif entity_type == EntityTypeEnum.DIAGNOSIS.value:
            return cls._normalize_diagnosis(raw)

        elif entity_type == EntityTypeEnum.MEDICATIONS.value:
            return cls._normalize_medications(raw)

        elif entity_type == EntityTypeEnum.LABORATORY_VALUES.value:
            return cls._normalize_laboratory_values(raw)

        elif entity_type == EntityTypeEnum.VITAL_SIGNS.value:
            return cls._normalize_vital_signs(raw)

        elif entity_type == EntityTypeEnum.DATES.value:
            return cls._normalize_dates(raw)

        elif entity_type == EntityTypeEnum.MEDICAL_RECORD_NUMBER.value:
            return cls._normalize_mrn(raw)

        return {"raw": raw}

    @classmethod
    def _normalize_patient_name(cls, raw: str) -> dict[str, Any]:
        clean = re.sub(r"^(pt|patient|name|\:|\-)+", "", raw, flags=re.IGNORECASE).strip()
        clean = re.sub(r"\s+", " ", clean).title()
        parts = clean.split()
        first_name = parts[0] if parts else clean
        last_name = parts[-1] if len(parts) > 1 else ""
        middle_name = " ".join(parts[1:-1]) if len(parts) > 2 else ""
        return {
            "full_name": clean,
            "first_name": first_name,
            "middle_name": middle_name,
            "last_name": last_name,
        }

    @classmethod
    def _normalize_hospital_name(cls, raw: str) -> dict[str, Any]:
        clean = re.sub(r"^(hospital|facility|facility\s*name|\:|\-)+", "", raw, flags=re.IGNORECASE).strip()
        clean = re.sub(r"\s+", " ", clean).title()
        return {
            "name": clean,
            "facility_type": "hospital" if "hospital" in clean.lower() else "clinic",
        }

    @classmethod
    def _normalize_doctor_name(cls, raw: str) -> dict[str, Any]:
        clean = re.sub(r"^(dr|doctor|provider|physician|\:|\-)+", "", raw, flags=re.IGNORECASE).strip()
        has_dr_prefix = bool(re.search(r"\b(dr|doctor|md|do)\b", raw, flags=re.IGNORECASE))
        clean_name = re.sub(r"\b(dr|doctor|md|do|prof)\.?", "", clean, flags=re.IGNORECASE).strip()
        clean_name = re.sub(r"\s+", " ", clean_name).title()
        return {
            "title": "Dr." if has_dr_prefix or not clean_name.startswith("Dr.") else "",
            "full_name": f"Dr. {clean_name}" if has_dr_prefix and not clean_name.startswith("Dr.") else clean_name,
            "clean_name": clean_name,
        }

    @classmethod
    def _normalize_age(cls, raw: str) -> dict[str, Any]:
        match = re.search(r"(\d+(\.\d+)?)\s*(years?|yrs?|y\/o|yo|months?|mos?|days?|d)?", raw, flags=re.IGNORECASE)
        if match:
            val = float(match.group(1)) if "." in match.group(1) else int(match.group(1))
            unit_str = (match.group(3) or "years").lower()
            if unit_str.startswith("y"):
                unit = "years"
            elif unit_str.startswith("m"):
                unit = "months"
            elif unit_str.startswith("d"):
                unit = "days"
            else:
                unit = "years"
            return {"value": val, "unit": unit, "formatted": f"{val} {unit}"}
        return {"value": None, "unit": "years", "raw": raw}

    @classmethod
    def _normalize_gender(cls, raw: str) -> dict[str, Any]:
        clean = raw.strip().lower()
        if clean in ["m", "male", "man", "boy"]:
            return {"code": "MALE", "display": "Male"}
        elif clean in ["f", "female", "woman", "girl"]:
            return {"code": "FEMALE", "display": "Female"}
        elif clean in ["other", "non-binary", "transgender"]:
            return {"code": "OTHER", "display": "Other"}
        return {"code": "UNKNOWN", "display": "Unknown", "raw": raw}

    @classmethod
    def _normalize_diagnosis(cls, raw: str) -> dict[str, Any]:
        clean = re.sub(r"^(dx|diagnosis|assessment|\:|\-)+", "", raw, flags=re.IGNORECASE).strip()
        icd_match = re.search(r"\b([A-Z][0-9][0-9A-Z](\.[0-9A-Z]{1,4})?)\b", clean)
        icd_code = icd_match.group(1) if icd_match else None
        return {
            "description": clean,
            "icd10_code": icd_code,
        }

    @classmethod
    def _normalize_medications(cls, raw: str) -> dict[str, Any]:
        clean = re.sub(r"^(rx|medication|med|\:|\-)+", "", raw, flags=re.IGNORECASE).strip()
        # Dose pattern e.g., 500 mg or 10mg
        dose_match = re.search(r"(\d+(\.\d+)?\s*(mg|g|mcg|ml|units?|pills?|capsules?|tablets?))", clean, flags=re.IGNORECASE)
        dosage = dose_match.group(1) if dose_match else None
        
        # Frequency pattern e.g. QD, BID, TID, QID, daily, twice daily
        freq_match = re.search(r"\b(qd|bid|tid|qid|daily|twice daily|three times daily|every \d+ hours?|prn)\b", clean, flags=re.IGNORECASE)
        frequency = freq_match.group(1) if freq_match else None

        drug_name = clean
        if dosage:
            drug_name = drug_name.replace(dosage, "")
        if frequency:
            drug_name = drug_name.replace(frequency, "")
        drug_name = re.sub(r"\s+", " ", drug_name).strip(", .-").title()

        return {
            "drug_name": drug_name or clean,
            "dosage": dosage,
            "frequency": frequency,
            "raw_text": raw,
        }

    @classmethod
    def _normalize_laboratory_values(cls, raw: str) -> dict[str, Any]:
        clean = re.sub(r"^(lab|laboratory|test|\:|\-)+", "", raw, flags=re.IGNORECASE).strip()
        match = re.search(r"([A-Za-z0-9\s\-\(\)]+?)[\:\=\s]+(\d+(\.\d+)?)\s*([A-Za-z\%/\^\d]+)?", clean)
        if match:
            test_name = match.group(1).strip().title()
            val = float(match.group(2)) if "." in match.group(2) else int(match.group(2))
            unit = match.group(4) or ""
            return {
                "test_name": test_name,
                "value": val,
                "unit": unit,
                "raw_text": raw,
            }
        # Fallback numeric extraction
        num_match = re.search(r"(\d+(\.\d+)?)", clean)
        val = float(num_match.group(1)) if num_match and "." in num_match.group(1) else (int(num_match.group(1)) if num_match else None)
        return {
            "test_name": clean,
            "value": val,
            "unit": "",
            "raw_text": raw,
        }

    @classmethod
    def _normalize_vital_signs(cls, raw: str) -> dict[str, Any]:
        clean = raw.strip()
        # Blood Pressure check: 120/80
        bp_match = re.search(r"(\d{2,3})\s*[\/\\\-]\s*(\d{2,3})", clean)
        if bp_match:
            sys_val = int(bp_match.group(1))
            dia_val = int(bp_match.group(2))
            return {
                "vital_type": "blood_pressure",
                "systolic": sys_val,
                "diastolic": dia_val,
                "unit": "mmHg",
                "formatted": f"{sys_val}/{dia_val} mmHg",
            }
        
        # Heart Rate / Pulse
        hr_match = re.search(r"\b(hr|pulse|heart rate)[\:\=\s]+(\d{2,3})\b", clean, flags=re.IGNORECASE)
        if hr_match or "bpm" in clean.lower():
            val_match = re.search(r"(\d{2,3})", clean)
            if val_match:
                return {
                    "vital_type": "heart_rate",
                    "value": int(val_match.group(1)),
                    "unit": "bpm",
                }

        # Temperature
        temp_match = re.search(r"(\d{2,3}(\.\d+)?)\s*(°?\s*[FC])", clean, flags=re.IGNORECASE)
        if temp_match or "temp" in clean.lower():
            val_match = re.search(r"(\d{2,3}(\.\d+)?)", clean)
            if val_match:
                val = float(val_match.group(1))
                unit = "C" if "c" in clean.lower() else "F"
                return {
                    "vital_type": "temperature",
                    "value": val,
                    "unit": unit,
                }

        # SpO2 / Oxygen Saturation
        spo2_match = re.search(r"(\d{2,3})\s*\%", clean)
        if spo2_match or "spo2" in clean.lower() or "o2" in clean.lower():
            val_match = re.search(r"(\d{2,3})", clean)
            if val_match:
                return {
                    "vital_type": "spo2",
                    "value": int(val_match.group(1)),
                    "unit": "%",
                }

        return {
            "vital_type": "generic",
            "raw_text": clean,
        }

    @classmethod
    def _normalize_dates(cls, raw: str) -> dict[str, Any]:
        clean = re.sub(r"^(date|dt|dob|on|\:|\-)+", "", raw, flags=re.IGNORECASE).strip()
        try:
            parsed = dateutil.parser.parse(clean, fuzzy=True)
            iso_str = parsed.strftime("%Y-%m-%d")
            return {
                "iso_date": iso_str,
                "year": parsed.year,
                "month": parsed.month,
                "day": parsed.day,
                "formatted": iso_str,
            }
        except (ValueError, OverflowError):
            return {
                "iso_date": None,
                "raw_text": raw,
            }

    @classmethod
    def _normalize_mrn(cls, raw: str) -> dict[str, Any]:
        clean = re.sub(r"^(mrn|medical record number|chart \#|id|\:|\-)+", "", raw, flags=re.IGNORECASE).strip()
        clean = re.sub(r"[\s]", "", clean).upper()
        return {
            "mrn": clean,
            "formatted": f"MRN-{clean}" if not clean.startswith("MRN") else clean,
        }
