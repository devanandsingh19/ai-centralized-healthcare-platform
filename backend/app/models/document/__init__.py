"""Document intelligence models — OCR, extraction, classification."""

from app.models.document.classification_history import DocumentClassificationHistory
from app.models.document.ocr_result import OCRProcessingResult

__all__ = [
    "OCRProcessingResult",
    "DocumentClassificationHistory",
]
