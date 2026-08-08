"""
Medical Entity Extraction package.

Exports service singleton, extractor strategies, validator, normalizer, and factory.
"""

from app.services.entity_extraction.ai_extractor import AIEntityExtractor
from app.services.entity_extraction.base import BaseMedicalEntityExtractor, RawExtractedEntity
from app.services.entity_extraction.factory import EntityExtractorFactory
from app.services.entity_extraction.hybrid_extractor import HybridEntityExtractor
from app.services.entity_extraction.normalizer import EntityNormalizer
from app.services.entity_extraction.rule_based_extractor import RuleBasedEntityExtractor
from app.services.entity_extraction.service import (
    MedicalEntityExtractionService,
    get_entity_extraction_service,
)
from app.services.entity_extraction.validator import EntityValidator

__all__ = [
    "AIEntityExtractor",
    "BaseMedicalEntityExtractor",
    "EntityExtractorFactory",
    "EntityNormalizer",
    "EntityValidator",
    "HybridEntityExtractor",
    "MedicalEntityExtractionService",
    "RawExtractedEntity",
    "RuleBasedEntityExtractor",
    "get_entity_extraction_service",
]
