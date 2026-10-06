"""
Local Hospital Source Feed Connectors.

Reads synthetic hospital feeds from JSON, CSV, or local interfaces.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

logger = logging.getLogger("feed_connector")


class LocalFeedConnector:
    """Connector for reading local synthetic hospital data exports."""

    def __init__(self, base_dir: Path):
        self.base_dir = base_dir

    def read_patient_feed(self, relative_path: str) -> list[dict[str, Any]]:
        """Read and parse local incoming patient registration records."""
        file_path = self.base_dir / relative_path
        if not file_path.exists():
            logger.warning("Feed file not found: %s", file_path)
            return []

        with open(file_path, "r", encoding="utf-8") as f:
            records = json.load(f)
            logger.info("Extracted %d local records from %s", len(records), file_path.name)
            return records
