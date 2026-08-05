"""
Abstract Base Class for Modular OCR Engines.

Defines standard interface contract for image and multi-page document OCR processing.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Sequence

from app.schemas.document.ocr import OCRConfig, OCRPageResult, OCRResult


class AbstractOCREngine(ABC):
    """Abstract contract for OCR processing engines."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Engine unique name e.g. tesseract, easyocr, mock."""
        pass

    @property
    @abstractmethod
    def is_available(self) -> bool:
        """Check whether engine binary or required python package is installed."""
        pass

    @property
    def supported_formats(self) -> list[str]:
        """Supported file extensions."""
        return ["pdf", "jpeg", "jpg", "png", "tiff", "tif", "bmp"]

    @property
    def supported_languages(self) -> list[str]:
        """Supported ISO language codes."""
        return ["en", "es", "fr", "de", "it"]

    @abstractmethod
    async def process_image_bytes(
        self,
        image_bytes: bytes,
        file_type: str,
        config: OCRConfig,
    ) -> Sequence[OCRPageResult]:
        """
        Process single image frame bytes and return list of page results.

        :param image_bytes: Raw image file content.
        :param file_type: Image format extension (jpeg, png, tiff, bmp).
        :param config: OCR execution settings.
        :return: Sequence of OCRPageResult objects.
        """
        pass

    @abstractmethod
    async def process_pdf_bytes(
        self,
        pdf_bytes: bytes,
        config: OCRConfig,
    ) -> Sequence[OCRPageResult]:
        """
        Process multi-page PDF document bytes and return sequence of OCRPageResult.

        :param pdf_bytes: Raw PDF document file content.
        :param config: OCR execution settings.
        :return: Sequence of OCRPageResult for each rendered page.
        """
        pass
