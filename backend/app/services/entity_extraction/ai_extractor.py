"""
AI NLP Medical Entity Extractor Strategy.

Simulates advanced deep-learning / NLP clinical model entity extraction,
serving as the primary or secondary fallback extraction strategy.
"""

from __future__ import annotations

import re

from app.models.ai.entity_extraction import EntityTypeEnum
from app.services.entity_extraction.base import BaseMedicalEntityExtractor, RawExtractedEntity


class AIEntityExtractor(BaseMedicalEntityExtractor):
    """AI/NLP model entity extractor with mock deep learning inference fallback."""

    def extract(self, text: str) -> list[RawExtractedEntity]:
        """Perform AI NLP entity extraction."""
        if not text:
            return []

        results: list[RawExtractedEntity] = []

        # Example NLP NER patterns with high AI model confidence signal
        ner_targets = [
            (EntityTypeEnum.PATIENT_NAME, r"\bpt\.?\s+([A-Z][a-z]+\s+[A-Z][a-z]+)\b", 0.94),
            (EntityTypeEnum.DOCTOR_NAME, r"\b(Dr\.\s+[A-Z][a-z]+\s+[A-Z][a-z]+)\b", 0.95),
            (EntityTypeEnum.HOSPITAL_NAME, r"\b([A-Z][a-zA-Z0-9\s]+(?:Hospital|Clinic|Medical Center))\b", 0.93),
            (EntityTypeEnum.AGE, r"\b(\d{1,3})\s*(?:yo|y/o|years old)\b", 0.96),
            (EntityTypeEnum.GENDER, r"\b(male|female|non-binary)\b", 0.96),
            (EntityTypeEnum.DIAGNOSIS, r"\b(?:diagnosed with|dx of|assessment:)\s+([A-Za-z0-9\s\-\.]+?)(?=\.|\n|\;|\Z)", 0.91),
            (EntityTypeEnum.MEDICATIONS, r"\b([A-Z][a-z0-9\-]+\s+\d+\s*(?:mg|mcg|g)\s*(?:qd|bid|tid|qid|daily)?)\b", 0.92),
            (EntityTypeEnum.LABORATORY_VALUES, r"\b([A-Z0-9\-]+[\:\=]\s*\d+(?:\.\d+)?\s*(?:mg/dL|g/dL|%|mmol/L))\b", 0.93),
            (EntityTypeEnum.VITAL_SIGNS, r"\b(BP\s*[\:\=]?\s*\d{2,3}/\d{2,3}|HR\s*[\:\=]?\s*\d{2,3}|Temp\s*[\:\=]?\s*\d{2,3}(?:\.\d+)?)\b", 0.94),
            (EntityTypeEnum.DATES, r"\b(\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4})\b", 0.97),
            (EntityTypeEnum.MEDICAL_RECORD_NUMBER, r"\b(MRN-?[A-Z0-9]{4,10})\b", 0.98),
        ]

        for entity_type, pattern, base_conf in ner_targets:
            for match in re.finditer(pattern, text, flags=re.IGNORECASE):
                val = match.group(1) if match.lastindex and match.lastindex >= 1 else match.group(0)
                val = val.strip()
                if val:
                    results.append(
                        RawExtractedEntity(
                            entity_type=entity_type,
                            raw_value=val,
                            confidence_score=base_conf,
                            start_char=match.start(),
                            end_char=match.end(),
                            metadata={"model": "deep_learning_nlp_ner_v2"},
                        )
                    )

        return results
