"""Document DTO schemas package."""

from app.schemas.document.classification import (
    ClassificationHistoryRead,
    ClassificationResult,
    ClassifierEngineType,
    ClassifyDocumentRequest,
    DocumentCategoryEnum,
    ExtractedHeaderMetadata,
    RuleMatchDetail,
)
from app.schemas.document.ocr import (
    OCRConfig,
    OCREngineInfo,
    OCREngineType,
    OCRJobStatus,
    OCRPageResult,
    OCRProcessRequest,
    OCRResult,
    OCRStatus,
    OCRWordBox,
)

__all__ = [
    # OCR
    "OCREngineType",
    "OCRStatus",
    "OCRConfig",
    "OCRWordBox",
    "OCRPageResult",
    "OCRResult",
    "OCRJobStatus",
    "OCRProcessRequest",
    "OCREngineInfo",
    # Classification
    "DocumentCategoryEnum",
    "ClassifierEngineType",
    "ExtractedHeaderMetadata",
    "RuleMatchDetail",
    "ClassificationResult",
    "ClassifyDocumentRequest",
    "ClassificationHistoryRead",
]
