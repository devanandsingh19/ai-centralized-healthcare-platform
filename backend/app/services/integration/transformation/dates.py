"""
Date and Timestamp Conversion Engine.
"""

import logging
from datetime import datetime, timezone
from typing import Optional, Union

logger = logging.getLogger(__name__)


class DateConverter:
    """
    Handles date parsing, ISO8601 formatting, and timestamp transformations.
    """

    COMMON_FORMATS = [
        "%Y-%m-%dT%H:%M:%SZ",
        "%Y-%m-%dT%H:%M:%S%z",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d",
        "%m/%d/%Y %H:%M:%S",
        "%m/%d/%Y",
        "%d/%m/%Y",
        "%Y%m%d",
    ]

    @classmethod
    def parse_datetime(cls, val: Union[str, int, float, datetime], source_format: Optional[str] = None) -> Optional[datetime]:
        """Parse raw string/numeric input into a UTC datetime object."""
        if val is None or val == "":
            return None

        if isinstance(val, datetime):
            return val if val.tzinfo else val.replace(tzinfo=timezone.utc)

        # Handle numeric epoch timestamp
        if isinstance(val, (int, float)):
            try:
                # Check if millisecond timestamp
                if val > 1e11:
                    val = val / 1000.0
                return datetime.fromtimestamp(val, tz=timezone.utc)
            except Exception:
                return None

        val_str = str(val).strip()

        # Try user specified source format first
        if source_format:
            try:
                dt = datetime.strptime(val_str, source_format)
                return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
            except ValueError:
                pass

        # Try common formats
        for fmt in cls.COMMON_FORMATS:
            try:
                dt = datetime.strptime(val_str, fmt)
                return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
            except ValueError:
                pass

        # Try ISO8601 strptime/fromisoformat fallback
        try:
            iso_clean = val_str.replace("Z", "+00:00")
            dt = datetime.fromisoformat(iso_clean)
            return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
        except Exception:
            pass

        logger.warning("Could not parse date string '%s'.", val_str)
        return None

    @classmethod
    def convert_date(
        cls,
        value: Union[str, int, float, datetime],
        source_format: Optional[str] = None,
        target_format: str = "%Y-%m-%dT%H:%M:%SZ",
    ) -> Optional[str]:
        """
        Convert date value into formatted target date string.

        :param value: Source date value.
        :param source_format: Expected input format (optional).
        :param target_format: Desired output strftime format.
        :return: Formatted string or None if unparseable.
        """
        dt = cls.parse_datetime(value, source_format)
        if not dt:
            return None
        return dt.strftime(target_format)
