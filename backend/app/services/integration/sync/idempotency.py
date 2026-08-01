"""
Idempotent Record Processing and Fingerprinting Engine.
"""

import hashlib
import json
import logging
from typing import Any

logger = logging.getLogger(__name__)


class IdempotentProcessor:
    """
    Guarantees idempotent record ingestion by maintaining entity SHA-256 fingerprint state cache.
    Re-processing an identical record payload is guaranteed to produce zero side-effects.
    """

    def __init__(self) -> None:
        self._processed_fingerprints: set[str] = set()

    def compute_fingerprint(self, record: dict[str, Any], entity_id_field: str = "id") -> str:
        """
        Compute a unique SHA-256 content fingerprint for a record dictionary.

        :param record: In-flight record dictionary.
        :param entity_id_field: Primary entity identifier key field.
        :return: SHA-256 hex string.
        """
        clean_record = {k: str(v) for k, v in sorted(record.items()) if not k.startswith("_")}
        serialized = json.dumps(clean_record, sort_keys=True)
        return hashlib.sha256(serialized.encode("utf-8")).hexdigest()

    def is_already_processed(self, record: dict[str, Any], entity_id_field: str = "id") -> bool:
        """Check if record fingerprint has already been processed."""
        fingerprint = self.compute_fingerprint(record, entity_id_field)
        return fingerprint in self._processed_fingerprints

    def mark_processed(self, record: dict[str, Any], entity_id_field: str = "id") -> str:
        """Mark record fingerprint as processed."""
        fingerprint = self.compute_fingerprint(record, entity_id_field)
        self._processed_fingerprints.add(fingerprint)
        return fingerprint

    def filter_idempotent(self, records: list[dict[str, Any]], entity_id_field: str = "id") -> tuple[list[dict[str, Any]], int]:
        """
        Filter a batch of records, returning only new/unprocessed records.

        :param records: List of record dictionary objects.
        :param entity_id_field: Primary entity key field.
        :return: Tuple of (unprocessed records list, skipped duplicate count).
        """
        unprocessed: list[dict[str, Any]] = []
        skipped_count = 0

        for rec in records:
            if self.is_already_processed(rec, entity_id_field):
                skipped_count += 1
            else:
                self.mark_processed(rec, entity_id_field)
                unprocessed.append(rec)

        return unprocessed, skipped_count

    def clear(self) -> None:
        """Clear fingerprint state cache."""
        self._processed_fingerprints.clear()
