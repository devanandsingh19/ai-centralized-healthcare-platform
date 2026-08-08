"""
Base Abstract Medical Entity Extractor Interface.

Defines the core contract and data structure for all entity extraction engines.
"""

from __future__ import annotations

import abc
from dataclasses import dataclass, field
from typing import Any, Optional

from app.models.ai.entity_extraction import EntityTypeEnum


@dataclass
class RawExtractedEntity:
    """Dataclass holding candidate entity before normalization and database persistence."""

    entity_type: EntityTypeEnum
    raw_value: str
    confidence_score: float = 0.0
    start_char: Optional[int] = None
    end_char: Optional[int] = None
    metadata: dict[str, Any] = field(default_factory=dict)


class BaseMedicalEntityExtractor(abc.ABC):
    """Abstract Base Class for Medical Entity Extraction engines."""

    @abc.abstractmethod
    def extract(self, text: str) -> list[RawExtractedEntity]:
        """
        Extract medical entities from source text string.

        Args:
            text: Unstructured medical text string.

        Returns:
            List of RawExtractedEntity candidate objects.
        """
        pass
