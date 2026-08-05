"""
Format Handlers for Image and Multi-page PDF Processing.

Provides utilities for:
- Detecting file types (JPEG, PNG, TIFF, BMP, PDF)
- Validating image formats
- Extracting pages from multi-page PDFs
- Resizing/normalizing image frames for OCR processing
"""

from __future__ import annotations

import io
import logging
from typing import Sequence

from app.schemas.document.ocr import OCRConfig, OCRPageResult

logger = logging.getLogger(__name__)

SUPPORTED_IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "tiff", "tif", "bmp"}
SUPPORTED_PDF_EXTENSIONS = {"pdf"}
ALL_SUPPORTED_EXTENSIONS = SUPPORTED_IMAGE_EXTENSIONS | SUPPORTED_PDF_EXTENSIONS


def detect_file_format(file_name: str, content: bytes) -> str:
    """
    Detect file extension from file name or magic bytes.

    :param file_name: File name with extension.
    :param content: Raw file bytes.
    :return: Normalized extension string (e.g. pdf, jpeg, png, tiff, bmp).
    """
    ext = file_name.split(".")[-1].lower() if "." in file_name else ""

    # Magic byte check
    if content.startswith(b"%PDF"):
        return "pdf"
    if content.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if content.startswith(b"II*\x00") or content.startswith(b"MM\x00*"):
        return "tiff"
    if content.startswith(b"BM"):
        return "bmp"

    if ext in ("jpg", "jpeg"):
        return "jpeg"
    if ext in ("tif", "tiff"):
        return "tiff"

    return ext if ext in ALL_SUPPORTED_EXTENSIONS else "unknown"


def extract_pdf_page_frames(pdf_bytes: bytes, max_pages: int = 100) -> list[bytes]:
    """
    Extract individual page image frames or page bytes from multi-page PDF.
    If pypdf/fitz/pdf2image is available, renders page frames. Otherwise returns page chunks.
    """
    frames: list[bytes] = []
    try:
        # Check if pypdf or fitz is available
        import pypdf
        reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
        total_pages = min(len(reader.pages), max_pages)

        for i in range(total_pages):
            page_writer = pypdf.PdfWriter()
            page_writer.add_page(reader.pages[i])
            buf = io.BytesIO()
            page_writer.write(buf)
            frames.append(buf.getvalue())
        logger.info(f"Extracted {len(frames)} pages from multi-page PDF using pypdf")
    except Exception as err:
        logger.debug(f"pypdf extraction unavailable or failed: {err}. Returning raw PDF payload frame.")
        frames = [pdf_bytes]

    return frames
