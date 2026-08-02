"""
CSV / Delimiter-Separated Value File Parser.
"""

import csv
import io
import logging
from collections.abc import Generator
from typing import Any

from app.services.integration.connectors.file.config import DetectedSchema, FileConnectorConfig
from app.services.integration.connectors.file.encoding import EncodingDetector
from app.services.integration.connectors.file.parsers.base import BaseFileParser
from app.services.integration.connectors.file.schema import SchemaDetector

logger = logging.getLogger(__name__)


class CsvFileParser(BaseFileParser):
    """
    Parser for CSV and DSV files with delimiter auto-detection and batch chunking.
    """

    CANDIDATE_DELIMITERS = [",", "\t", "|", ";"]

    def detect_delimiter(self, text_sample: str) -> str:
        """Auto-detect delimiter from text sample."""
        if not text_sample:
            return ","

        # Try csv.Sniffer
        try:
            sniffer = csv.Sniffer()
            dialect = sniffer.sniff(text_sample, delimiters=",\t|;")
            return dialect.delimiter
        except Exception:
            pass

        # Fallback to character count in first line
        first_line = text_sample.splitlines()[0] if text_sample.splitlines() else ""
        counts = {delim: first_line.count(delim) for delim in self.CANDIDATE_DELIMITERS}
        best_delim = max(counts, key=counts.get)
        return best_delim if counts[best_delim] > 0 else ","

    def _decode_content(self, content: bytes, config: FileConnectorConfig) -> tuple[str, str]:
        """Decode content bytes and return (text_str, delimiter)."""
        encoding = EncodingDetector.detect_encoding(content, config.encoding)
        text = content.decode(encoding, errors="replace")

        delimiter = config.delimiter
        if not delimiter:
            delimiter = self.detect_delimiter(text[:4096])

        return text, delimiter

    def detect_schema(self, content: bytes, config: FileConnectorConfig) -> DetectedSchema:
        records = self.parse_records(content, config)
        sample = records[:50]
        _, delim = self._decode_content(content, config)
        return SchemaDetector.detect_schema(sample, delimiter=delim)

    def parse_records(self, content: bytes, config: FileConnectorConfig) -> list[dict[str, Any]]:
        text, delimiter = self._decode_content(content, config)
        reader = csv.reader(io.StringIO(text), delimiter=delimiter)

        rows = list(reader)
        if not rows:
            return []

        # Skip configured header rows if any
        if config.batch_config.skip_header_rows > 0:
            rows = rows[config.batch_config.skip_header_rows:]

        if not rows:
            return []

        if config.has_header:
            headers = [h.strip() if config.batch_config.trim_whitespace else h for h in rows[0]]
            data_rows = rows[1:]
        else:
            headers = [f"col_{i}" for i in range(len(rows[0]))]
            data_rows = rows

        records: list[dict[str, Any]] = []
        for row in data_rows:
            if not row or all(c.strip() == "" for c in row):
                continue

            rec = {}
            for i, val in enumerate(row):
                header = headers[i] if i < len(headers) else f"col_{i}"
                v = val.strip() if config.batch_config.trim_whitespace else val
                rec[header] = v
            records.append(rec)

        return records

    def parse_batches(
        self, content: bytes, config: FileConnectorConfig
    ) -> Generator[list[dict[str, Any]], None, None]:
        records = self.parse_records(content, config)
        batch_size = config.batch_config.batch_size

        for i in range(0, len(records), batch_size):
            yield records[i : i + batch_size]
