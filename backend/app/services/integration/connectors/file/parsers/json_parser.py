"""
JSON and Line-Delimited NDJSON File Parser.
"""

import json
import logging
from collections.abc import Generator
from typing import Any

from app.services.integration.connectors.file.config import DetectedSchema, FileConnectorConfig
from app.services.integration.connectors.file.encoding import EncodingDetector
from app.services.integration.connectors.file.parsers.base import BaseFileParser
from app.services.integration.connectors.file.schema import SchemaDetector

logger = logging.getLogger(__name__)


class JsonFileParser(BaseFileParser):
    """
    Parser for JSON array and line-delimited NDJSON files.
    """

    def detect_schema(self, content: bytes, config: FileConnectorConfig) -> DetectedSchema:
        records = self.parse_records(content, config)
        sample = records[:50]
        return SchemaDetector.detect_schema(sample)

    def parse_records(self, content: bytes, config: FileConnectorConfig) -> list[dict[str, Any]]:
        encoding = EncodingDetector.detect_encoding(content, config.encoding)
        text = content.decode(encoding, errors="replace").strip()

        if not text:
            return []

        # Attempt standard JSON array parse
        if text.startswith("["):
            try:
                data = json.loads(text)
                if isinstance(data, list):
                    return [r for r in data if isinstance(r, dict)]
            except json.JSONDecodeError:
                pass

        # Attempt JSON object with root array field
        if text.startswith("{"):
            try:
                data = json.loads(text)
                if isinstance(data, dict):
                    # Look for list property
                    for v in data.values():
                        if isinstance(v, list) and v and isinstance(v[0], dict):
                            return v
                    return [data]
            except json.JSONDecodeError:
                pass

        # Attempt NDJSON / JSON lines parse
        records: list[dict[str, Any]] = []
        for line in text.splitlines():
            line_clean = line.strip()
            if not line_clean:
                continue
            try:
                item = json.loads(line_clean)
                if isinstance(item, dict):
                    records.append(item)
            except json.JSONDecodeError:
                continue

        return records

    def parse_batches(
        self, content: bytes, config: FileConnectorConfig
    ) -> Generator[list[dict[str, Any]], None, None]:
        records = self.parse_records(content, config)
        batch_size = config.batch_config.batch_size

        for i in range(0, len(records), batch_size):
            yield records[i : i + batch_size]
