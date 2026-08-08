"""
Structured Data Mapper.

Extracts and maps raw OCR output text into canonical payloads across 7 healthcare domain schemas:
Patient, Encounter, Diagnosis, Medication, Lab Result, Observation, Medical Document.
"""

from __future__ import annotations

import re
from typing import Any, Tuple

from app.models.ai.structured_extraction import TargetEntityTypeEnum
from app.services.structured_extraction.transformer import StructuredDataTransformer


class StructuredDataMapper:
    """Mapper for converting OCR text into structured domain record payloads."""

    @classmethod
    def map_ocr_to_domain_records(cls, text: str) -> list[Tuple[TargetEntityTypeEnum, dict[str, Any], float]]:
        """
        Parse raw OCR output text and produce candidate mapped records for target entity schemas.

        Returns:
            List of Tuples: (TargetEntityTypeEnum, mapped_data_dict, confidence_score)
        """
        if not text:
            return []

        records: list[Tuple[TargetEntityTypeEnum, dict[str, Any], float]] = []

        # 1. Map Medical Document Metadata
        doc_record = cls._map_document(text)
        if doc_record:
            records.append((TargetEntityTypeEnum.MEDICAL_DOCUMENT, doc_record, 0.90))

        # 2. Map Patient Demographics
        patient_record = cls._map_patient(text)
        if patient_record and (patient_record.get("first_name") or patient_record.get("last_name") or patient_record.get("mrn")):
            records.append((TargetEntityTypeEnum.PATIENT, patient_record, 0.88))

        # 3. Map Encounter Details
        encounter_record = cls._map_encounter(text)
        if encounter_record and (encounter_record.get("encounter_type") or encounter_record.get("reason") or encounter_record.get("provider_name")):
            records.append((TargetEntityTypeEnum.ENCOUNTER, encounter_record, 0.85))

        # 4. Map Diagnoses
        diagnoses_list = cls._map_diagnoses(text)
        for diag in diagnoses_list:
            records.append((TargetEntityTypeEnum.DIAGNOSIS, diag, 0.86))

        # 5. Map Medications
        medications_list = cls._map_medications(text)
        for med in medications_list:
            records.append((TargetEntityTypeEnum.MEDICATION, med, 0.87))

        # 6. Map Laboratory Results
        labs_list = cls._map_lab_results(text)
        for lab in labs_list:
            records.append((TargetEntityTypeEnum.LAB_RESULT, lab, 0.89))

        # 7. Map Observations / Vital Signs
        observations_list = cls._map_observations(text)
        for obs in observations_list:
            records.append((TargetEntityTypeEnum.OBSERVATION, obs, 0.91))

        return records

    @classmethod
    def _map_patient(cls, text: str) -> dict[str, Any]:
        p_name_match = re.search(r"(?:Patient\s*Name|Patient|Pt\.?)\s*[\:\=]\s*([A-Za-z\s\.\,\'\-]+?)(?=\n|\,|\;|\bDOB|\bAge|\bSex|\bMRN|\Z)", text, re.I)
        dob_match = re.search(r"(?:DOB|Date\s*of\s*Birth)\s*[\:\=]\s*([A-Za-z0-9\s\,\/\-]+?)(?=\n|\,|\;|\Z)", text, re.I)
        gender_match = re.search(r"(?:Gender|Sex)\s*[\:\=]\s*(Male|Female|Other|Unknown|M|F)\b", text, re.I)
        mrn_match = re.search(r"(?:MRN|Medical\s*Record\s*Number|Chart\s*\#)\s*[\:\=]\s*([A-Za-z0-9\-]+)", text, re.I)
        hosp_match = re.search(r"(?:Hospital|Facility)\s*[\:\=]\s*([A-Za-z0-9\s\.\,\'\-\&]+?)(?=\n|\,|\;|\Z)", text, re.I)

        full_name = p_name_match.group(1).strip() if p_name_match else None
        first_name = None
        last_name = None
        middle_name = None

        if full_name:
            clean = StructuredDataTransformer.clean_name(full_name)
            if clean:
                parts = clean.split()
                first_name = parts[0] if parts else None
                last_name = parts[-1] if len(parts) > 1 else None
                middle_name = " ".join(parts[1:-1]) if len(parts) > 2 else None

        return {
            "first_name": first_name,
            "middle_name": middle_name,
            "last_name": last_name,
            "date_of_birth": StructuredDataTransformer.format_date(dob_match.group(1)) if dob_match else None,
            "gender": StructuredDataTransformer.normalize_gender(gender_match.group(1)) if gender_match else "unknown",
            "mrn": mrn_match.group(1).upper() if mrn_match else None,
            "hospital_name": hosp_match.group(1).strip().title() if hosp_match else None,
        }

    @classmethod
    def _map_encounter(cls, text: str) -> dict[str, Any]:
        type_match = re.search(r"(?:Encounter\s*Type|Visit\s*Type|Visit)\s*[\:\=]\s*([A-Za-z\s]+?)(?=\n|\,|\;|\Z)", text, re.I)
        reason_match = re.search(r"(?:Reason\s*for\s*Visit|Chief\s*Complaint|Reason)\s*[\:\=]\s*([^\.\n]+)", text, re.I)
        provider_match = re.search(r"(?:Provider|Attending|Doctor|Dr\.?)\s*[\:\=]\s*([A-Za-z\s\.\,\'\-]+?)(?=\n|\,|\;|\Z)", text, re.I)
        date_match = re.search(r"(?:Admission\s*Date|Visit\s*Date|Encounter\s*Date|Date)\s*[\:\=]\s*([A-Za-z0-9\s\,\/\-]+?)(?=\n|\,|\;|\Z)", text, re.I)

        return {
            "encounter_type": type_match.group(1).strip().lower() if type_match else "outpatient",
            "status": "completed",
            "start_time": StructuredDataTransformer.format_datetime(date_match.group(1)) if date_match else None,
            "reason": reason_match.group(1).strip() if reason_match else None,
            "provider_name": provider_match.group(1).strip() if provider_match else None,
        }

    @classmethod
    def _map_diagnoses(cls, text: str) -> list[dict[str, Any]]:
        diagnoses = []
        matches = re.finditer(r"(?:Diagnosis|Assessment|Impression|Dx)\s*[\:\=]\s*([^\.\n]+(?:\([A-Z0-9\.]+\))?)", text, re.I)
        for m in matches:
            val = m.group(1).strip()
            icd = StructuredDataTransformer.extract_icd10(val)
            clean_desc = re.sub(r"\([A-Z0-9\.]+\)", "", val).strip()
            diagnoses.append({
                "diagnosis_text": clean_desc or val,
                "icd10_code": icd,
                "category": "encounter_diagnosis",
                "clinical_status": "active",
                "onset_date": None,
            })
        return diagnoses

    @classmethod
    def _map_medications(cls, text: str) -> list[dict[str, Any]]:
        meds = []
        matches = re.finditer(r"(?:Medication|Medications|Rx|Prescription)\s*[\:\=]\s*([^\.\n]+)", text, re.I)
        for m in matches:
            val = m.group(1).strip()
            dose_m = re.search(r"(\d+(\.\d+)?\s*(mg|g|mcg|ml|units?))", val, re.I)
            freq_m = re.search(r"\b(qd|bid|tid|qid|daily|twice daily|prn)\b", val, re.I)
            drug = val
            if dose_m:
                drug = drug.replace(dose_m.group(1), "")
            if freq_m:
                drug = drug.replace(freq_m.group(1), "")
            drug = re.sub(r"\s+", " ", drug).strip(", .-").title()

            meds.append({
                "drug_name": drug or val,
                "dosage": dose_m.group(1) if dose_m else None,
                "frequency": freq_m.group(1) if freq_m else None,
                "status": "active",
            })
        return meds

    @classmethod
    def _map_lab_results(cls, text: str) -> list[dict[str, Any]]:
        labs = []
        matches = re.finditer(r"\b((?:HbA1c|Glucose|Hemoglobin|WBC|Platelets|Creatinine|Sodium|Potassium)\s*[\:\=]\s*(\d+(?:\.\d+)?)\s*([A-Za-z\%/\^\d]+)?)\b", text, re.I)
        for m in matches:
            t_name = m.group(1).split(":")[0].split("=")[0].strip()
            num_val = StructuredDataTransformer.extract_float(m.group(2))
            unit = m.group(3) or ""
            labs.append({
                "test_name": t_name,
                "result_value": num_val,
                "unit": unit.strip(),
                "abnormal_flag": "normal",
            })
        return labs

    @classmethod
    def _map_observations(cls, text: str) -> list[dict[str, Any]]:
        obs = []
        # BP
        bp_match = re.search(r"(?:BP|Blood\s*Pressure)\s*[\:\=]\s*(\d{2,3})\s*[\/\\\-]\s*(\d{2,3})", text, re.I)
        if bp_match:
            obs.append({
                "observation_type": "blood_pressure",
                "systolic": int(bp_match.group(1)),
                "diastolic": int(bp_match.group(2)),
                "unit": "mmHg",
            })
        # HR
        hr_match = re.search(r"(?:HR|Heart\s*Rate|Pulse)\s*[\:\=]\s*(\d{2,3})", text, re.I)
        if hr_match:
            obs.append({
                "observation_type": "heart_rate",
                "value": float(hr_match.group(1)),
                "unit": "bpm",
            })
        # Temp
        temp_match = re.search(r"(?:Temp|Temperature)\s*[\:\=]\s*(\d{2,3}(?:\.\d+)?)", text, re.I)
        if temp_match:
            obs.append({
                "observation_type": "temperature",
                "value": float(temp_match.group(1)),
                "unit": "F" if "f" in text.lower() else "C",
            })
        return obs

    @classmethod
    def _map_document(cls, text: str) -> dict[str, Any] | None:
        type_match = re.search(r"(?:Document\s*Type|Type)\s*[\:\=]\s*([A-Za-z\s\_]+)", text, re.I)
        fac_match = re.search(r"(?:Hospital|Facility)\s*[\:\=]\s*([A-Za-z0-9\s\.\,\'\-\&]+)", text, re.I)
        date_match = re.search(r"(?:Date)\s*[\:\=]\s*([A-Za-z0-9\s\,\/\-]+)", text, re.I)

        title = "Clinical Extraction Document"
        if type_match:
            title = f"{type_match.group(1).strip().title()} Record"

        return {
            "title": title,
            "document_type": type_match.group(1).strip().lower() if type_match else "clinical_note",
            "facility_name": fac_match.group(1).strip().title() if fac_match else None,
            "document_date": StructuredDataTransformer.format_date(date_match.group(1)) if date_match else None,
            "summary": text[:200] + "..." if len(text) > 200 else text,
        }
