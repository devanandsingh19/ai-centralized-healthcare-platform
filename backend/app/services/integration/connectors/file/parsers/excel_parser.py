"""
Excel Workbook Spreadsheet Parser.
"""

import io
import logging
from collections.abc import Generator
from typing import Any

from app.services.integration.connectors.file.config import DetectedSchema, FileConnectorConfig
from app.services.integration.connectors.file.parsers.base import BaseFileParser
from app.services.integration.connectors.file.schema import SchemaDetector

logger = logging.getLogger(__name__)


class ExcelFileParser(BaseFileParser):
    """
    Parser for Excel spreadsheet workbooks (.xlsx / .xls).
    """

    def detect_schema(self, content: bytes, config: FileConnectorConfig) -> DetectedSchema:
        records = self.parse_records(content, config)
        sample = records[:50]
        return SchemaDetector.detect_schema(sample)

    def parse_records(self, content: bytes, config: FileConnectorConfig) -> list[dict[str, Any]]:
        # Attempt openpyxl / pandas if installed, else fallback to CSV-like tabular stream decoding
        try:
            import openpyxl  # type: ignore

            wb = openpyxl.load_workbook(filename=io.BytesIO(content), data_only=True)
            sheet_name = config.sheet_name or wb.sheetnames[0]
            ws = wb[sheet_name] if sheet_name in wb.sheetnames else wb.active

            rows = list(ws.iter_rows(values_only=True))
            if not rows:
                return []

            if config.batch_config.skip_header_rows > 0:
                rows = rows[config.batch_config.skip_header_rows:]

            if not rows:
                return []

            if config.has_header:
                headers = [str(cell).strip() if cell is not None else f"col_{i}" for i, cell in enumerate(rows[0])]
                data_rows = rows[1:]
            else:
                headers = [f"col_{i}" for i in range(len(rows[0]))]
                data_rows = rows

            records: list[dict[str, Any]] = []
            for row in data_rows:
                if not row or all(c is None for c in row):
                    continue
                rec = {}
                for i, val in enumerate(row):
                    header = headers[i] if i < len(headers) else f"col_{i}"
                    rec[header] = "" if val is None else str(val).strip()
                records.append(rec)

            return records

        except ImportError:
            # Fallback mock/tabular text decoder if openpyxl not in environment
            logger.info("openpyxl library not installed; using tabular stream fallback")
            text = content.decode("utf-8", errors="replace")
            lines = [line.strip().split(",") for line in text.splitlines() if line.strip()]
            if not lines:
                return []

            headers = lines[0] if config.has_header else [f"col_{i}" for i in range(len(lines[0]))]
            data_rows = lines[1:] if config.has_header else lines

            records = []
            for row in data_rows:
                rec = {headers[i]: row[i] for i in range(min(len(headers), len(row)))}
                records.append(rec)
            return records

    def parse_batches(
        self, content: bytes, config: FileConnectorConfig
    ) -> Generator[list[dict[str, Any]], None, None]:
        records = self.parse_records(content, config)
        batch_size = config.batch_config.batch_size

        for i in range(0, len(records), batch_size):
            yield records[i : i + batch_size]
