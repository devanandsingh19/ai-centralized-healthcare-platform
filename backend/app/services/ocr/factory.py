"""
OCR Factory for Dynamic Engine Instantiation and Management.

Selects and instantiates the optimal OCR engine (Tesseract, EasyOCR, Mock)
based on configuration settings and runtime environment availability.
"""

from __future__ import annotations

import logging
from typing import Optional

from app.schemas.document.ocr import OCRConfig, OCREngineInfo, OCREngineType
from app.services.ocr.base import AbstractOCREngine
from app.services.ocr.easyocr_engine import EasyOCREngine
from app.services.ocr.mock_engine import MockOCREngine
from app.services.ocr.tesseract_engine import TesseractOCREngine

logger = logging.getLogger(__name__)


class OCRFactory:
    """Factory registry for instantiating and inspecting OCR engines."""

    def __init__(self) -> None:
        self._engines: dict[str, AbstractOCREngine] = {
            "tesseract": TesseractOCREngine(),
            "easyocr": EasyOCREngine(),
            "mock": MockOCREngine(),
        }

    def get_engine(self, engine_type: str | OCREngineType | None = None) -> AbstractOCREngine:
        """
        Get OCR engine instance matching requested engine_type or optimal available.

        :param engine_type: Engine type ("tesseract", "easyocr", "auto", "mock").
        :return: AbstractOCREngine instance.
        """
        key = str(engine_type.value if isinstance(engine_type, OCREngineType) else engine_type or "auto").lower()

        if key == "tesseract":
            return self._engines["tesseract"]
        elif key == "easyocr":
            return self._engines["easyocr"]
        elif key == "mock":
            return self._engines["mock"]

        # AUTO selection logic
        if self._engines["tesseract"].is_available:
            logger.info("[OCRFactory] AUTO selected Tesseract OCR engine")
            return self._engines["tesseract"]
        elif self._engines["easyocr"].is_available:
            logger.info("[OCRFactory] AUTO selected EasyOCR engine")
            return self._engines["easyocr"]
        else:
            logger.info("[OCRFactory] AUTO selected Mock/Fallback engine")
            return self._engines["mock"]

    def list_engine_info(self) -> list[OCREngineInfo]:
        """List health and availability info for all registered engines."""
        info_list: list[OCREngineInfo] = []

        # Tesseract
        tess = self._engines["tesseract"]
        info_list.append(
            OCREngineInfo(
                name=tess.name,
                description="Tesseract OCR C++ optical character recognition engine",
                is_available=tess.is_available,
                supported_languages=tess.supported_languages,
                supported_formats=tess.supported_formats,
            )
        )

        # EasyOCR
        easy = self._engines["easyocr"]
        info_list.append(
            OCREngineInfo(
                name=easy.name,
                description="EasyOCR deep learning optical character recognition engine",
                is_available=easy.is_available,
                supported_languages=easy.supported_languages,
                supported_formats=easy.supported_formats,
            )
        )

        # Mock
        mock = self._engines["mock"]
        info_list.append(
            OCREngineInfo(
                name=mock.name,
                description="Deterministic Mock/Fallback OCR engine for testing",
                is_available=mock.is_available,
                supported_languages=mock.supported_languages,
                supported_formats=mock.supported_formats,
            )
        )
        return info_list


_default_ocr_factory = OCRFactory()


def get_ocr_factory() -> OCRFactory:
    """Return default singleton OCRFactory instance."""
    return _default_ocr_factory
