"""
Base Clinical Validator Interface.

Defines the core contract and data structure for all AI-assisted validation rule modules.
"""

from __future__ import annotations

import abc
from dataclasses import dataclass, field
from typing import Any, Optional

from app.models.ai.clinical_validation import AnomalyTypeEnum, IssueSeverityEnum


@dataclass
class ValidationIssue:
    """Dataclass holding detected validation anomaly information."""

    anomaly_type: AnomalyTypeEnum
    severity: IssueSeverityEnum
    field_name: str
    message: str
    raw_value: Optional[str] = None
    normalized_value: Optional[dict[str, Any]] = None
    suggested_action: Optional[str] = None
    is_flagged_for_review: bool = True


class BaseClinicalValidator(abc.ABC):
    """Abstract Base Class for Clinical Data Validation Modules."""

    @abc.abstractmethod
    def validate(self, payload: dict[str, Any]) -> list[ValidationIssue]:
        """
        Validate medical data payload dict and detect anomalies.

        Args:
            payload: Unstructured or mapped medical record dictionary.

        Returns:
            List of detected ValidationIssue items.
        """
        pass
