"""
Duplicate Detection and Deduplication for File Ingestion.
"""

import hashlib
import json
import logging
from typing import Any

from app.services.integration.connectors.file.config import (
    DuplicateDetectionConfig,
    DuplicateStrategy,
)

logger = logging.getLogger(__name__)


class DuplicateDetector:
    """
    Identifies duplicate records in data streams using SHA-256 content hashing or composite business keys.
    """

    def __init__(self, config: DuplicateDetectionConfig) -> None:
        self.config = config
        self._seen_hashes: set[str] = set()

    def compute_record_hash(self, record: dict[str, Any]) -> str:
        """Compute SHA-256 hash or composite key for a record dictionary."""
        if self.config.strategy == "business_key" and self.config.business_key_columns:
            key_values = [str(record.get(col, "")).strip().lower() for col in self.config.business_key_columns]
            composite = "|".join(key_values)
            return hashlib.sha256(composite.encode("utf-8")).hexdigest()

        # Default full row content hash
        sorted_record = {k: str(v) for k, v in sorted(record.items()) if not k.startswith("_")}
        serialized = json.dumps(sorted_record, sort_keys=True)
        return hashlib.sha256(serialized.encode("utf-8")).hexdigest()

    def process_records(self, records: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], int]:
        """
        Filter or flag duplicate records based on configured strategy.

        :param records: List of raw parsed record dictionaries.
        :return: Tuple of (processed records list, duplicate count).
        """
        if not self.config.enabled:
            return records, 0

        clean_records: list[dict[str, Any]] = []
        duplicate_count = 0

        for rec in records:
            rec_hash = self.compute_record_hash(rec)
            is_dup = rec_hash in self._seen_hashes

            if is_dup:
                duplicate_count += 1
                if self.config.action == DuplicateStrategy.FAIL:
                    raise ValueError(f"Duplicate record detected for key/hash: {rec_hash}")
                elif self.config.action == DuplicateStrategy.FLAG:
                    tagged_rec = dict(rec)
                    tagged_rec["_is_duplicate"] = True
                    tagged_rec["_duplicate_hash"] = rec_hash
                    clean_records.append(tagged_rec)
                elif self.config.action == DuplicateStrategy.SKIP:
                    logger.debug("Skipping duplicate record with hash %s", rec_hash)
                    continue
            else:
                self._seen_hashes.add(rec_hash)
                clean_records.append(rec)

        return clean_records, duplicate_count

    def clear(self) -> None:
        """Reset internal hash history."""
        self._seen_hashes.clear()
