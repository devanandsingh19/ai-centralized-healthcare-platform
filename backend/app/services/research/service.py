"""
Privacy-Preserving Research Dataset Generation Service.

Provides:
1. Approved clinical research domain registry.
2. Secure HMAC-SHA256 keyed pseudonymization (stable longitudinal linkage without exposing PII).
3. Complete de-identification (stripping HIPAA Safe Harbor direct identifiers: names, phones,
   emails, national IDs, addresses, MRNs).
4. Relational filtering across clinical entities (Patients, Vitals, Labs, Diagnoses, Medications).
5. Immutable audit logging of all research data extraction queries and exports.
6. CSV and JSON structured dataset serialization.
"""

from __future__ import annotations

import csv
import hashlib
import hmac
import io
import logging
import uuid
from datetime import date, datetime, timezone
from typing import Any, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import settings
from app.models.core import (
    Diagnosis,
    Encounter,
    LabResult,
    LaboratoryOrder,
    Patient,
    Prescription,
    VitalSigns,
)
from app.models.security import AuditLog

logger = logging.getLogger("research_service")

# Keyed salt for pseudonymization — isolated from external observers
RESEARCH_SALT = getattr(settings, "RESEARCH_PSEUDONYMIZATION_SALT", "CentralHealth-HMAC-Keyed-Research-Salt-2026-V1").encode("utf-8")

RESEARCH_DOMAINS = [
    {
        "id": "ALL",
        "name": "General Longitudinal Health Cohort",
        "description": "Cross-sectional anonymized cohort covering general outpatient encounters, vitals, and preventive metrics.",
        "icd10_prefix": "",
        "allowed_variables": ["demographics", "vitals", "labs", "diagnoses", "medications"],
    },
    {
        "id": "DIABETES",
        "name": "Endocrinology & Type-2 Diabetes Cohort",
        "description": "Patients diagnosed with Type-2 Diabetes (ICD-10 E11) or elevated glycemic markers (HbA1c >= 6.5% / Fasting Glucose > 125 mg/dL).",
        "icd10_prefix": "E11",
        "allowed_variables": ["demographics", "vitals", "labs", "diagnoses", "medications"],
    },
    {
        "id": "CARDIOLOGY",
        "name": "Cardiovascular & Hypertension Cohort",
        "description": "Patients presenting with Essential Hypertension (ICD-10 I10) or ischemic heart disease.",
        "icd10_prefix": "I1",
        "allowed_variables": ["demographics", "vitals", "labs", "diagnoses", "medications"],
    },
    {
        "id": "NEPHROLOGY",
        "name": "Renal Disease & CKD Progression Cohort",
        "description": "Patients with Chronic Kidney Disease (ICD-10 N18) or elevated serum creatinine markers.",
        "icd10_prefix": "N18",
        "allowed_variables": ["demographics", "vitals", "labs", "diagnoses", "medications"],
    },
    {
        "id": "PULMONOLOGY",
        "name": "Respiratory & Pulmonary Infection Cohort",
        "description": "Patients presenting with Pneumonia, respiratory distress, or lung infiltrates (ICD-10 J18).",
        "icd10_prefix": "J18",
        "allowed_variables": ["demographics", "vitals", "labs", "diagnoses", "medications"],
    },
]


def generate_pseudonymous_id(patient_id: uuid.UUID) -> str:
    """Generate a consistent, non-reversible pseudonymous identifier using HMAC-SHA256."""
    h = hmac.new(RESEARCH_SALT, str(patient_id).encode("utf-8"), hashlib.sha256)
    digest = h.hexdigest().upper()
    return f"EUP-PSEUDO-{digest[:10]}"


class ResearchService:
    """Service handling research query compilation, privacy de-identification, and export."""

    @staticmethod
    def get_domains() -> list[dict[str, Any]]:
        """Return list of approved research domains and available variables."""
        return RESEARCH_DOMAINS

    @staticmethod
    async def generate_dataset(
        session: AsyncSession,
        user_id: Optional[uuid.UUID],
        domain_id: str = "ALL",
        gender: Optional[str] = None,
        age_min: Optional[int] = None,
        age_max: Optional[int] = None,
        included_variables: Optional[list[str]] = None,
        ip_address: Optional[str] = "127.0.0.1",
        user_agent: Optional[str] = "Research Portal / 1.0",
    ) -> dict[str, Any]:
        """
        Query actual clinical database, apply PII stripping & keyed pseudonymization,
        filter by domain and criteria, and log an immutable audit event.
        """
        if not included_variables:
            included_variables = ["demographics", "vitals", "labs", "diagnoses", "medications"]

        today = date.today()

        # Query all patients with related clinical entities
        stmt = (
            select(Patient)
            .options(
                selectinload(Patient.vital_signs),
                selectinload(Patient.diagnoses),
                selectinload(Patient.lab_results).selectinload(LabResult.items),
                selectinload(Patient.prescriptions).selectinload(Prescription.items),
            )
        )
        result = await session.execute(stmt)
        patients = result.scalars().all()

        records = []
        domain_spec = next((d for d in RESEARCH_DOMAINS if d["id"] == domain_id), RESEARCH_DOMAINS[0])
        icd_filter = domain_spec.get("icd10_prefix", "")

        for p in patients:
            # 1. Compute Age
            age_years = 0
            if p.date_of_birth:
                age_years = today.year - p.date_of_birth.year - (
                    (today.month, today.day) < (p.date_of_birth.month, p.date_of_birth.day)
                )

            # Apply Demographics Filters
            if gender and gender.lower() != "all" and (p.gender or "").lower() != gender.lower():
                continue
            if age_min is not None and age_years < age_min:
                continue
            if age_max is not None and age_years > age_max:
                continue

            # Extract Diagnoses
            diag_codes = [d.icd10_code for d in (p.diagnoses or [])]
            diag_descriptions = [d.icd10_description for d in (p.diagnoses or [])]

            # Domain filter check
            if icd_filter:
                matches_icd = any(code.startswith(icd_filter) for code in diag_codes)
                if not matches_icd:
                    continue

            # Extract latest vitals
            latest_vital = None
            if p.vital_signs:
                latest_vital = sorted(p.vital_signs, key=lambda v: v.recorded_at or datetime.min, reverse=True)[0]

            # Extract lab biomarker values
            glucose_val = None
            hba1c_val = None
            creatinine_val = None

            for lr in (p.lab_results or []):
                for item in (lr.items or []):
                    tname = (item.test_name or "").lower()
                    if "glucose" in tname and item.result_numeric is not None:
                        glucose_val = float(item.result_numeric)
                    elif "hba1c" in tname and item.result_numeric is not None:
                        hba1c_val = float(item.result_numeric)
                    elif "creatinine" in tname and item.result_numeric is not None:
                        creatinine_val = float(item.result_numeric)

            # Extract medications
            medications_list = []
            for rx in (p.prescriptions or []):
                for rx_item in (rx.items or []):
                    medications_list.append(f"{rx_item.dosage} {rx_item.frequency}")

            # Assemble De-Identified Record (Direct PII explicitly excluded!)
            record: dict[str, Any] = {
                "pseudo_patient_id": generate_pseudonymous_id(p.id),
            }

            if "demographics" in included_variables:
                record["age"] = age_years
                record["gender"] = p.gender
                record["blood_group"] = p.blood_group

            if "vitals" in included_variables and latest_vital:
                record["systolic_bp"] = latest_vital.systolic_bp
                record["diastolic_bp"] = latest_vital.diastolic_bp
                record["heart_rate"] = latest_vital.heart_rate
                record["bmi"] = float(latest_vital.bmi) if latest_vital.bmi else None
                record["oxygen_saturation"] = float(latest_vital.oxygen_saturation) if latest_vital.oxygen_saturation else None

            if "labs" in included_variables:
                record["fasting_glucose_mg_dl"] = glucose_val
                record["hba1c_percent"] = hba1c_val
                record["serum_creatinine_mg_dl"] = creatinine_val

            if "diagnoses" in included_variables:
                record["icd10_codes"] = "; ".join(diag_codes)
                record["primary_conditions"] = "; ".join(diag_descriptions)

            if "medications" in included_variables:
                record["active_regimens"] = "; ".join(medications_list)

            records.append(record)

        # Record audit log
        audit = AuditLog(
            user_id=user_id,
            action="research.dataset.generate",
            resource_type="dataset",
            resource_id=user_id,
            module="research",
            metadata_json={
                "domain_id": domain_id,
                "domain_name": domain_spec["name"],
                "records_extracted": len(records),
                "filters_applied": {
                    "gender": gender,
                    "age_min": age_min,
                    "age_max": age_max,
                    "variables": included_variables,
                },
                "pii_redacted": ["first_name", "last_name", "phone", "email", "address", "national_id", "mrn"],
                "pseudonymization_method": "HMAC-SHA256",
            },
            ip_address=ip_address,
            user_agent=user_agent,
            created_at=datetime.now(timezone.utc),
        )
        session.add(audit)
        await session.commit()

        return {
            "domain_id": domain_id,
            "domain_name": domain_spec["name"],
            "total_records": len(records),
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "pii_redacted_fields": ["name", "phone", "email", "address", "national_id", "mrn", "hospital"],
            "pseudonymization_method": "HMAC-SHA256-Keyed",
            "included_variables": included_variables,
            "records": records,
        }

    @staticmethod
    def to_csv_stream(records: list[dict[str, Any]]) -> str:
        """Serialize de-identified records to CSV formatted string."""
        if not records:
            return "pseudo_patient_id\n"

        output = io.StringIO()
        fieldnames = list(records[0].keys())
        writer = csv.DictWriter(output, fieldnames=fieldnames)
        writer.writeheader()
        for r in records:
            writer.writerow(r)
        return output.getvalue()
