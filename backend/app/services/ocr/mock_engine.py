"""
Mock/Fallback OCR Processing Engine.

Provides deterministic OCR extraction for testing and environment fallback.
"""

from __future__ import annotations

import logging
from typing import Sequence

from app.schemas.document.ocr import OCRConfig, OCRPageResult, OCRWordBox
from app.services.ocr.base import AbstractOCREngine
from app.services.ocr.format_handlers import extract_pdf_page_frames

logger = logging.getLogger(__name__)


class MockOCREngine(AbstractOCREngine):
    """Mock/Fallback OCR engine for unit tests and default fallback."""

    @property
    def name(self) -> str:
        return "mock"

    @property
    def is_available(self) -> bool:
        return True

    async def process_image_bytes(
        self,
        image_bytes: bytes,
        file_type: str,
        config: OCRConfig,
    ) -> Sequence[OCRPageResult]:
        """Extract text from image bytes using mock extraction engine."""
        logger.info(f"[MockOCREngine] Processing {file_type.upper()} image ({len(image_bytes)} bytes)")
        sample_text = (
            "PATIENT MEDICAL REPORT\n"
            "Patient Name: John Doe\n"
            "Date of Birth: 1980-05-12\n"
            "Diagnosis: Type 2 Diabetes Mellitus\n"
            "Medication: Metformin 500mg BD\n"
            "Lab Results: Glucose Fasting 110 mg/dL (Elevated)\n"
            "Status: Stable"
        )
        words = [
            OCRWordBox(text="PATIENT", confidence=0.98, x0=10, y0=10, x1=80, y1=25),
            OCRWordBox(text="MEDICAL", confidence=0.97, x0=90, y0=10, x1=160, y1=25),
            OCRWordBox(text="REPORT", confidence=0.99, x0=170, y0=10, x1=240, y1=25),
            OCRWordBox(text="John", confidence=0.95, x0=10, y0=35, x1=50, y1=50),
            OCRWordBox(text="Doe", confidence=0.96, x0=55, y0=35, x1=90, y1=50),
        ]
        return [
            OCRPageResult(
                page_number=1,
                text=sample_text,
                confidence=0.96,
                width=800,
                height=1000,
                word_boxes=words,
            )
        ]

    async def process_pdf_bytes(
        self,
        pdf_bytes: bytes,
        config: OCRConfig,
    ) -> Sequence[OCRPageResult]:
        """Extract text from multi-page PDF using mock engine."""
        frames = extract_pdf_page_frames(pdf_bytes, max_pages=config.max_pages)
        pages: list[OCRPageResult] = []

        for idx, _frame in enumerate(frames, start=1):
            page_text = (
                f"--- MEDICAL RECORD DOCUMENT - PAGE {idx} ---\n"
                f"Page {idx} Content: Clinical Observations & Lab Data\n"
                f"Recorded Timestamp: 2026-08-05\n"
                f"Physician Signoff: Dr. Sarah Jenkins, MD"
            )
            words = [
                OCRWordBox(text=f"PAGE-{idx}", confidence=0.98, x0=10, y0=10, x1=80, y1=25),
                OCRWordBox(text="CLINICAL", confidence=0.95, x0=90, y0=10, x1=160, y1=25),
            ]
            pages.append(
                OCRPageResult(
                    page_number=idx,
                    text=page_text,
                    confidence=0.95,
                    width=850,
                    height=1100,
                    word_boxes=words,
                )
            )
        return pages
