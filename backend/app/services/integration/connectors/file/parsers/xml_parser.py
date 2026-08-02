"""
XML Document File Parser with Record Tag Auto-Discovery.
"""

import logging
import xml.etree.ElementTree as ET
from collections.abc import Generator
from typing import Any

from app.services.integration.connectors.file.config import DetectedSchema, FileConnectorConfig
from app.services.integration.connectors.file.encoding import EncodingDetector
from app.services.integration.connectors.file.parsers.base import BaseFileParser
from app.services.integration.connectors.file.schema import SchemaDetector

logger = logging.getLogger(__name__)


class XmlFileParser(BaseFileParser):
    """
    Parser for XML document files with automatic repeating record element tag detection.
    """

    def _element_to_dict(self, elem: ET.Element) -> dict[str, Any]:
        """Convert XML element and child tags into a dictionary object."""
        result: dict[str, Any] = dict(elem.attrib)

        for child in elem:
            tag = child.tag
            # Remove namespace if present
            if "}" in tag:
                tag = tag.split("}", 1)[1]

            if len(child) == 0:
                val = child.text.strip() if child.text else ""
            else:
                val = self._element_to_dict(child)

            if tag in result:
                if isinstance(result[tag], list):
                    result[tag].append(val)
                else:
                    result[tag] = [result[tag], val]
            else:
                result[tag] = val

        return result

    def detect_schema(self, content: bytes, config: FileConnectorConfig) -> DetectedSchema:
        records = self.parse_records(content, config)
        sample = records[:50]

        root_tag = None
        try:
            encoding = EncodingDetector.detect_encoding(content, config.encoding)
            text = content.decode(encoding, errors="replace")
            root = ET.fromstring(text)
            root_tag = root.tag
            if "}" in root_tag:
                root_tag = root_tag.split("}", 1)[1]
        except Exception:
            pass

        return SchemaDetector.detect_schema(sample, root_element=root_tag)

    def parse_records(self, content: bytes, config: FileConnectorConfig) -> list[dict[str, Any]]:
        encoding = EncodingDetector.detect_encoding(content, config.encoding)
        text = content.decode(encoding, errors="replace").strip()

        if not text:
            return []

        try:
            root = ET.fromstring(text)
        except ET.ParseError as err:
            logger.warning("XML parse error: %s", err)
            return []

        record_tag = config.xml_record_tag

        # If record tag not explicitly configured, discover repeating child element tag
        if not record_tag:
            tag_counts: dict[str, int] = {}
            for child in root:
                tag = child.tag
                if "}" in tag:
                    tag = tag.split("}", 1)[1]
                tag_counts[tag] = tag_counts.get(tag, 0) + 1

            if tag_counts:
                record_tag = max(tag_counts, key=tag_counts.get)

        records: list[dict[str, Any]] = []

        if record_tag:
            for elem in root.iter():
                clean_tag = elem.tag.split("}", 1)[1] if "}" in elem.tag else elem.tag
                if clean_tag == record_tag:
                    rec = self._element_to_dict(elem)
                    records.append(rec)
        else:
            # Fallback: convert direct children
            for child in root:
                rec = self._element_to_dict(child)
                records.append(rec)

        return records

    def parse_batches(
        self, content: bytes, config: FileConnectorConfig
    ) -> Generator[list[dict[str, Any]], None, None]:
        records = self.parse_records(content, config)
        batch_size = config.batch_config.batch_size

        for i in range(0, len(records), batch_size):
            yield records[i : i + batch_size]
