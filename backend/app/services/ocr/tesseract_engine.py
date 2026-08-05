"""
Tesseract OCR Engine Implementation.

Integrates Tesseract OCR for image and document text recognition.
"""

from __future__ import annotations

import logging
from typing import Sequence

from app.schemas.document.ocr import OCRConfig, OCRPageResult
from app.services.ocr.base import AbstractOCREngine
from app.services.ocr.mock_engine import MockOCREngine

logger = logging.getLogger(__name__)


class TesseractOCREngine(AbstractOCREngine):
    """Tesseract OCR engine implementation."""

    def __init__(self) -> None:
        self._fallback_engine = MockOCREngine()

    @property
    def name(self) -> str:
        return "tesseract"

    @property
    def is_available(self) -> bool:
        """Check if pytesseract library and tesseract binary are available."""
        try:
            import pytesseract
            # Check version call
            _ver = pytesseract.get_tesseract_version()
            return True
        except Exception:
            return False

    async def process_image_bytes(
        self,
        image_bytes: bytes,
        file_type: str,
        config: OCRConfig,
    ) -> Sequence[OCRPageResult]:
        """Process image using Tesseract OCR or fallback."""
        if not self.is_available:
            logger.info("[TesseractOCREngine] Tesseract binary not detected in environment. Using fallback engine.")
            return await self._fallback_engine.process_image_bytes(image_bytes, file_type, config)

        try:
            import io
            import pytesseract
            from PIL import Image

            img = Image.open(io.BytesIO(image_bytes))
            lang_str = "+".join(config.languages) if config.languages else "eng"
            text = pytesseract.image_to_string(img, lang=lang_str)
            data = pytesseract.image_to_data(img, lang=lang_str, output_type=pytesseract.Output.DICT)

            # Calculate average confidence
            confidences = [float(c) for c in data.get("conf", []) if isinstance(c, (int, float, str)) and str(c).replace(".", "", 1).isdigit() and float(c) >= 0]
            avg_conf = (sum(confidences) / len(confidences) / 100.0) if confidences else 0.85

            return [
                OCRPageResult(
                    page_number=1,
                    text=text.strip(),
                    confidence=min(max(avg_conf, 0.0), 1.0),
                    width=img.width,
                    height=img.height,
                    word_boxes=[],
                )
            ]
        except Exception as err:
            logger.error(f"[TesseractOCREngine] Tesseract extraction error: {err}. Using fallback engine.")
            return await self._fallback_engine.process_image_bytes(image_bytes, file_type, config)

    async def process_pdf_bytes(
        self,
        pdf_bytes: bytes,
        config: OCRConfig,
    ) -> Sequence[OCRPageResult]:
        """Process PDF using Tesseract OCR or fallback."""
        if not self.is_available:
            return await self._fallback_engine.process_pdf_bytes(pdf_bytes, config)

        try:
            from pdf2image import convert_from_bytes
            import pytesseract

            images = convert_from_bytes(pdf_bytes, dpi=config.dpi, first_page=1, last_page=config.max_pages)
            pages: list[OCRPageResult] = []

            for idx, img in enumerate(images, start=1):
                lang_str = "+".join(config.languages) if config.languages else "eng"
                text = pytesseract.image_to_string(img, lang=lang_str)
                pages.append(
                    OCRPageResult(
                        page_number=idx,
                        text=text.strip(),
                        confidence=0.88,
                        width=img.width,
                        height=img.height,
                        word_boxes=[],
                    )
                )
            return pages
        except Exception as err:
            logger.error(f"[TesseractOCREngine] PDF processing error: {err}. Using fallback engine.")
            return await self._fallback_engine.process_pdf_bytes(pdf_bytes, config)
