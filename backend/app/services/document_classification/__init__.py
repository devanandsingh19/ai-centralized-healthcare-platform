"""Medical Document Classification Service package."""

from app.services.document_classification.ai_classifier import AIDocumentClassifier
from app.services.document_classification.base import AbstractDocumentClassifier
from app.services.document_classification.factory import (
    DocumentClassifierFactory,
    get_classifier_factory,
)
from app.services.document_classification.rule_based_classifier import (
    RuleBasedDocumentClassifier,
)
from app.services.document_classification.service import (
    DocumentClassificationService,
    get_document_classification_service,
)

__all__ = [
    "AbstractDocumentClassifier",
    "RuleBasedDocumentClassifier",
    "AIDocumentClassifier",
    "DocumentClassifierFactory",
    "get_classifier_factory",
    "DocumentClassificationService",
    "get_document_classification_service",
]
