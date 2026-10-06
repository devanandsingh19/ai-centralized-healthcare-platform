"""
Edge Payload Validation Module for Hospital Agent.

Ensures normalized payloads comply with central API requirements before network transmission.
"""

from __future__ import annotations

import logging
import re
from typing import Any

logger = logging.getLogger("validator")


class PayloadValidator:
    """Validates normalized patient and clinical payloads."""

    @staticmethod
    def validate_patient(patient: dict[str, Any]) -> tuple[bool, list[str]]:
        """Validate patient payload structure and contents."""
        errors: list[str] = []

        if not patient.get("first_name"):
            errors.append("Missing required field: first_name")
        if not patient.get("last_name"):
            errors.append("Missing required field: last_name")
        if patient.get("gender") not in ("male", "female", "other", "unknown"):
            errors.append(f"Invalid gender value: {patient.get('gender')}")

        dob = patient.get("date_of_birth")
        if dob and not re.match(r"^\d{4}-\d{2}-\d{2}$", dob):
            errors.append(f"Invalid date_of_birth format (must be YYYY-MM-DD): {dob}")

        if not patient.get("hospital_id"):
            errors.append("Missing required field: hospital_id")

        is_valid = len(errors) == 0
        return is_valid, errors
