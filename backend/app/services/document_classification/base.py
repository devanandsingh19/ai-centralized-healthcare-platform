"""
Abstract Base Class for Medical Document Classifiers.

Defines standard interface contract for document classification engines.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.schemas.document.classification import ClassificationResult


class AbstractDocumentClassifier(ABC):
    """Abstract contract for document classification backends."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Classifier unique name e.g. rule_based, ai_classifier."""
        pass

    @abstractmethod
    async def classify_text(self, text: str) -> ClassificationResult:
        """
        Classify input document text string into a target category with confidence score and metadata.

        :param text: Raw text or OCR output text of the document.
        :return: ClassificationResult model containing predicted category, confidence, and metadata.
        """
        pass
