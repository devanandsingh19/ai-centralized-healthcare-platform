"""
Factory for Medical Entity Extractor Strategies.

Provides central instantiation for rule-based, AI, and hybrid extraction engines.
"""

from __future__ import annotations

from app.models.ai.entity_extraction import ExtractorTypeEnum
from app.services.entity_extraction.ai_extractor import AIEntityExtractor
from app.services.entity_extraction.base import BaseMedicalEntityExtractor
from app.services.entity_extraction.hybrid_extractor import HybridEntityExtractor
from app.services.entity_extraction.rule_based_extractor import RuleBasedEntityExtractor


class EntityExtractorFactory:
    """Factory class for creating extractor strategy instances."""

    @staticmethod
    def get_extractor(
        extractor_type: str | ExtractorTypeEnum = ExtractorTypeEnum.HYBRID,
    ) -> BaseMedicalEntityExtractor:
        """
        Instantiate and return the requested extractor engine strategy.

        Args:
            extractor_type: ExtractorTypeEnum or string ('rule_based', 'ai_nlp', 'hybrid')

        Returns:
            BaseMedicalEntityExtractor instance
        """
        if isinstance(extractor_type, ExtractorTypeEnum):
            extractor_type = extractor_type.value

        t = (extractor_type or "").lower().strip()

        if t == ExtractorTypeEnum.RULE_BASED.value:
            return RuleBasedEntityExtractor()
        elif t == ExtractorTypeEnum.AI_NLP.value:
            return AIEntityExtractor()
        elif t == ExtractorTypeEnum.HYBRID.value or not t:
            return HybridEntityExtractor()
        else:
            # Fallback default
            return HybridEntityExtractor()
