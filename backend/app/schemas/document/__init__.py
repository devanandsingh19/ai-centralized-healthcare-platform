"""Document DTO schemas package."""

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
    "OCREngineType",
    "OCRStatus",
    "OCRConfig",
    "OCRWordBox",
    "OCRPageResult",
    "OCRResult",
    "OCRJobStatus",
    "OCRProcessRequest",
    "OCREngineInfo",
]
