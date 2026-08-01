"""
Encoding Detector for File Ingestion.
"""

import logging
from typing import Union

from app.services.integration.connectors.file.config import EncodingType

logger = logging.getLogger(__name__)


class EncodingDetector:
    """
    Detects text file character encoding via Byte Order Mark (BOM) inspection and heuristic decoding.
    """

    BOM_MAP = [
        (b"\xef\xbb\xbf", "utf-8-sig"),
        (b"\xff\xfe\x00\x00", "utf-32-le"),
        (b"\x00\x00\xfe\xff", "utf-32-be"),
        (b"\xff\xfe", "utf-16-le"),
        (b"\xfe\xff", "utf-16-be"),
    ]

    @classmethod
    def detect_encoding(cls, content: bytes, configured_encoding: Union[str, EncodingType] = EncodingType.AUTO) -> str:
        """
        Detect file text encoding from raw bytes sample.

        :param content: Raw bytes from start of file.
        :param configured_encoding: Explicit encoding or EncodingType.AUTO.
        :return: Normalised python encoding string (e.g. 'utf-8', 'utf-8-sig', 'iso-8859-1').
        """
        enc_str = configured_encoding.value if isinstance(configured_encoding, EncodingType) else str(configured_encoding)
        if enc_str.lower() != "auto":
            return enc_str

        if not content:
            return "utf-8"

        # Check Byte Order Mark (BOM)
        for bom_bytes, encoding_name in cls.BOM_MAP:
            if content.startswith(bom_bytes):
                logger.info("Detected encoding '%s' via Byte Order Mark (BOM)", encoding_name)
                return encoding_name

        # Attempt UTF-8 decoding first
        try:
            content.decode("utf-8")
            return "utf-8"
        except UnicodeDecodeError:
            pass

        # Attempt ISO-8859-1 / Windows-1252 fallback
        try:
            content.decode("iso-8859-1")
            return "iso-8859-1"
        except UnicodeDecodeError:
            pass

        return "utf-8"
