"""
Duplicate Fields Clinical Validator.

Identifies duplicate entity entries, redundant extracted fields,
or conflicting duplicate attributes within the same document payload.
"""

from __future__ import annotations

from typing import Any

from app.models.ai.clinical_validation import AnomalyTypeEnum, IssueSeverityEnum
from app.services.clinical_validation.base import BaseClinicalValidator, ValidationIssue


class DuplicateFieldValidator(BaseClinicalValidator):
    """Validator for detecting duplicate or redundant clinical fields."""

    def validate(self, payload: dict[str, Any]) -> list[ValidationIssue]:
        """Detect duplicate fields or redundant extracted entities."""
        issues: list[ValidationIssue] = []
        if not payload:
            return issues

        records = payload.get("records") or payload.get("entities") or []
        if not isinstance(records, list) or len(records) < 2:
            return issues

        seen_keys = {}

        for idx, rec in enumerate(records):
            if isinstance(rec, dict):
                entity_type = str(rec.get("target_entity_type") or rec.get("entity_type") or rec.get("type") or "").upper()
                raw_val = str(rec.get("raw_value") or rec.get("mapped_data") or rec.get("value") or "").lower().strip()
                
                if not entity_type or not raw_val:
                    continue

                key = (entity_type, raw_val)
                if key in seen_keys:
                    prev_idx = seen_keys[key]
                    issues.append(
                        ValidationIssue(
                            anomaly_type=AnomalyTypeEnum.DUPLICATE_FIELD,
                            severity=IssueSeverityEnum.LOW,
                            field_name=f"{entity_type.lower()}_item_{idx}",
                            raw_value=raw_val,
                            message=f"Duplicate field extraction detected for '{entity_type}' (matches item #{prev_idx}).",
                            suggested_action="Deduplicate redundant extracted items.",
                        )
                    )
                else:
                    seen_keys[key] = idx

        return issues
