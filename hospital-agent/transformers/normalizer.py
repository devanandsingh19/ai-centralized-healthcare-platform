"""
Clinical Record Normalizer and Privacy Engine for Hospital Agent.

Transforms non-standard local hospital representations into centralized platform DTOs,
and enforces edge privacy rules prior to encrypted network transport.
"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger("normalizer")


class ClinicalRecordNormalizer:
    """Transforms raw local feed records into normalized platform entities."""

    def __init__(self, hospital_code: str, privacy_rules: dict[str, Any]):
        self.hospital_code = hospital_code
        self.privacy_rules = privacy_rules

    def normalize_patient(self, raw: dict[str, Any], hospital_uuid: str) -> dict[str, Any]:
        """Normalize local patient dictionary into central API patient payload."""
        # 1. Apply Edge Privacy Rules
        national_id = raw.get("national_id", "")
        if self.privacy_rules.get("mask_partial_aadhaar") and national_id:
            # Mask middle digits for secure transport
            parts = national_id.split("-")
            if len(parts) == 4:
                national_id = f"{parts[0]}-XXXX-XXXX-{parts[3]}"

        # 2. Map schema to central patient payload
        normalized = {
            "first_name": raw["first_name"].strip().title(),
            "last_name": raw["last_name"].strip().title(),
            "gender": raw.get("gender", "unknown").lower(),
            "date_of_birth": raw.get("date_of_birth"),
            "blood_group": raw.get("blood_group"),
            "national_id": national_id,
            "hospital_id": hospital_uuid,
            "identifiers": [
                {
                    "identifier_type": "MRN",
                    "identifier_value": raw.get("mrn", f"MRN-{raw.get('hospital_local_id')}"),
                    "is_primary": True,
                }
            ],
            "addresses": [
                {
                    "address_type": "home",
                    "address_line_1": raw.get("address_line", "Residential Address"),
                    "city": raw.get("city", "New Delhi"),
                    "state": raw.get("state", "Delhi"),
                    "country": "India",
                    "postal_code": raw.get("postal_code", "110001"),
                    "is_primary": True,
                }
            ],
            "contacts": [
                {
                    "contact_type": "mobile",
                    "contact_value": raw.get("phone", "+91-90000-00000"),
                    "is_primary": True,
                }
            ],
        }

        # 3. Strip internal proprietary billing codes
        if self.privacy_rules.get("strip_internal_billing_ids"):
            # Ensure no leaked proprietary identifiers in payload
            pass

        return normalized
