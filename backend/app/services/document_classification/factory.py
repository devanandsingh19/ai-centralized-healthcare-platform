"""
Document Classifier Factory for Dynamic Classifier Instantiation.

Selects and instantiates the target document classifier (rule_based, ai_classifier).
"""

from __future__ import annotations

import logging
from typing import Optional

from app.schemas.document.classification import ClassifierEngineType
from app.services.document_classification.ai_classifier import AIDocumentClassifier
from app.services.document_classification.base import AbstractDocumentClassifier
from app.services.document_classification.rule_based_classifier import (
    RuleBasedDocumentClassifier,
)

logger = logging.getLogger(__name__)


class DocumentClassifierFactory:
    """Factory registry for instantiating document classifiers."""

    def __init__(self) -> None:
        self._classifiers: dict[str, AbstractDocumentClassifier] = {
            "rule_based": RuleBasedDocumentClassifier(),
            "ai_classifier": AIDocumentClassifier(),
        }

    def get_classifier(self, engine_type: str | ClassifierEngineType | None = None) -> AbstractDocumentClassifier:
        """
        Get document classifier instance matching requested engine_type.

        :param engine_type: Classifier type ("rule_based", "ai_classifier", "hybrid").
        :return: AbstractDocumentClassifier instance.
        """
        key = str(engine_type.value if isinstance(engine_type, ClassifierEngineType) else engine_type or "rule_based").lower()

        if key == "ai_classifier":
            return self._classifiers["ai_classifier"]
        return self._classifiers["rule_based"]


_default_classifier_factory = DocumentClassifierFactory()


def get_classifier_factory() -> DocumentClassifierFactory:
    """Return default singleton DocumentClassifierFactory instance."""
    return _default_classifier_factory
