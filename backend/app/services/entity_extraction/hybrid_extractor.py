"""
Hybrid Medical Entity Extractor Strategy.

Combines rule-based and AI/NLP extractors, merging entity predictions,
deduplicating overlapping spans, and boosting confidence scores for matching entities.
"""

from __future__ import annotations

from app.services.entity_extraction.ai_extractor import AIEntityExtractor
from app.services.entity_extraction.base import BaseMedicalEntityExtractor, RawExtractedEntity
from app.services.entity_extraction.rule_based_extractor import RuleBasedEntityExtractor


class HybridEntityExtractor(BaseMedicalEntityExtractor):
    """Ensemble hybrid extractor combining rule-based heuristics and AI model predictions."""

    def __init__(self) -> None:
        self.rule_extractor = RuleBasedEntityExtractor()
        self.ai_extractor = AIEntityExtractor()

    def extract(self, text: str) -> list[RawExtractedEntity]:
        """Perform hybrid entity extraction with ensemble deduplication."""
        if not text:
            return []

        rule_results = self.rule_extractor.extract(text)
        ai_results = self.ai_extractor.extract(text)

        merged: list[RawExtractedEntity] = []
        seen_keys = set()

        # Add rule-based results
        for r in rule_results:
            key = (r.entity_type.value, r.raw_value.lower().strip())
            seen_keys.add(key)
            merged.append(r)

        # Merge AI results, boosting confidence if detected by both strategies
        for a in ai_results:
            key = (a.entity_type.value, a.raw_value.lower().strip())
            if key in seen_keys:
                # Boost confidence of matching entity found by both rule and AI models
                for existing in merged:
                    if (existing.entity_type.value, existing.raw_value.lower().strip()) == key:
                        existing.confidence_score = min(0.99, max(existing.confidence_score, a.confidence_score) + 0.05)
                        existing.metadata["hybrid_consensus"] = True
            else:
                seen_keys.add(key)
                merged.append(a)

        return merged
