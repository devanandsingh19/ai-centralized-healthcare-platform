"""
Structured Data Transformer.

Transforms raw OCR snippets into standard clinical data types, ISO dates,
canonical codes, and numeric measurements.
"""

from __future__ import annotations

import dateutil.parser
import re
from typing import Any


class StructuredDataTransformer:
    """Transformation utilities for clinical field normalization."""

    @classmethod
    def format_date(cls, val: Any) -> str | None:
        """Parse raw date string to ISO-8601 YYYY-MM-DD."""
        if not val:
            return None
        if isinstance(val, str):
            clean = val.strip()
            try:
                dt = dateutil.parser.parse(clean, fuzzy=True)
                return dt.strftime("%Y-%m-%d")
            except (ValueError, OverflowError):
                pass
        return None

    @classmethod
    def format_datetime(cls, val: Any) -> str | None:
        """Parse raw datetime string to ISO-8601 string."""
        if not val:
            return None
        if isinstance(val, str):
            clean = val.strip()
            try:
                dt = dateutil.parser.parse(clean, fuzzy=True)
                return dt.isoformat()
            except (ValueError, OverflowError):
                pass
        return None

    @classmethod
    def normalize_gender(cls, val: Any) -> str:
        """Standardize gender to male, female, other, or unknown."""
        if not val:
            return "unknown"
        clean = str(val).strip().lower()
        if clean in ["m", "male", "man", "boy"]:
            return "male"
        elif clean in ["f", "female", "woman", "girl"]:
            return "female"
        elif clean in ["other", "non-binary", "transgender"]:
            return "other"
        return "unknown"

    @classmethod
    def extract_float(cls, val: Any) -> float | None:
        """Extract float value from string."""
        if val is None:
            return None
        if isinstance(val, (int, float)):
            return float(val)
        match = re.search(r"(\d+(\.\d+)?)", str(val))
        if match:
            return float(match.group(1))
        return None

    @classmethod
    def extract_icd10(cls, val: Any) -> str | None:
        """Extract ICD-10 code pattern e.g. I10 or E11.9."""
        if not val:
            return None
        match = re.search(r"\b([A-Z][0-9][0-9A-Z](\.[0-9A-Z]{1,4})?)\b", str(val))
        return match.group(1) if match else None

    @classmethod
    def clean_name(cls, val: Any) -> str | None:
        """Title case clean name string."""
        if not val:
            return None
        clean = re.sub(r"[\d\:\#\=]", "", str(val)).strip()
        clean = re.sub(r"\s+", " ", clean).title()
        return clean if len(clean) >= 2 else None
