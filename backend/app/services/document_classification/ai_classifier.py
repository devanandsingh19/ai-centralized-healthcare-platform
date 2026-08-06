"""
Pluggable AI/LLM Medical Document Classifier Stub.

Establishes abstract architectural contract and pluggable stub for future AI/LLM classifiers
(e.g., BioBERT, ClinicalBERT, Llama/Med-PaLM Transformer models) without altering service interfaces.
"""

from __future__ import annotations

import logging
import time

from app.schemas.document.classification import (
    ClassificationResult,
    DocumentCategoryEnum,
    ExtractedHeaderMetadata,
)
from app.services.document_classification.base import AbstractDocumentClassifier
from app.services.document_classification.rule_based_classifier import RuleBasedDocumentClassifier

logger = logging.getLogger(__name__)


class AIDocumentClassifier(AbstractDocumentClassifier):
    """Pluggable AI classifier architecture for future deep learning / LLM models."""

    def __init__(self, model_name: str = "biobert-base-cased-v1") -> None:
        self.model_name = model_name
        self._fallback_classifier = RuleBasedDocumentClassifier()

    @property
    def name(self) -> str:
        return "ai_classifier"

    @property
    def is_available(self) -> bool:
        """Check if AI model weights or transformer packages are loaded."""
        return False  # Pluggable stub architecture for future AI injection

    async def classify_text(self, text: str) -> ClassificationResult:
        """Classify text using AI model or delegate to rule-based fallback."""
        if not self.is_available:
            logger.info(f"[AIDocumentClassifier] AI model '{self.model_name}' not loaded. Utilizing rule-based classifier fallback.")
            fallback_res = await self._fallback_classifier.classify_text(text)
            return ClassificationResult(
                classified_category=fallback_res.classified_category,
                confidence_score=fallback_res.confidence_score,
                classifier_used=f"ai_stub_fallback({fallback_res.classifier_used})",
                extracted_metadata=fallback_res.extracted_metadata,
                rule_matches=fallback_res.rule_matches,
                processing_time_seconds=fallback_res.processing_time_seconds,
            )

        # Future AI Transformer Inference Logic Placeholder
        start_time = time.time()
        return ClassificationResult(
            classified_category=DocumentCategoryEnum.UNKNOWN,
            confidence_score=0.0,
            classifier_used=self.name,
            extracted_metadata=ExtractedHeaderMetadata(),
            rule_matches=[],
            processing_time_seconds=round(time.time() - start_time, 4),
        )
