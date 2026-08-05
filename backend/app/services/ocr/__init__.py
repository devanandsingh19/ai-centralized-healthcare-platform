"""OCR Infrastructure Service package."""

from app.services.ocr.base import AbstractOCREngine
from app.services.ocr.easyocr_engine import EasyOCREngine
from app.services.ocr.factory import OCRFactory, get_ocr_factory
from app.services.ocr.job_queue import OCRJobQueue, get_ocr_job_queue
from app.services.ocr.mock_engine import MockOCREngine
from app.services.ocr.ocr_service import OCRService, get_ocr_service
from app.services.ocr.storage import OCRStorageService, get_ocr_storage_service
from app.services.ocr.tesseract_engine import TesseractOCREngine

__all__ = [
    "AbstractOCREngine",
    "TesseractOCREngine",
    "EasyOCREngine",
    "MockOCREngine",
    "OCRFactory",
    "get_ocr_factory",
    "OCRStorageService",
    "get_ocr_storage_service",
    "OCRJobQueue",
    "get_ocr_job_queue",
    "OCRService",
    "get_ocr_service",
]
