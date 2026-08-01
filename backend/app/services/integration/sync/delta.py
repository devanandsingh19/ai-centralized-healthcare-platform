"""
Delta Synchronization Engine for Change Data Tracking and Diffing.
"""

import hashlib
import json
import logging
from typing import Any

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class DeltaSyncStream(BaseModel):
    """Value object holding categorized delta change streams."""

    added: list[dict[str, Any]] = Field(default_factory=list)
    modified: list[dict[str, Any]] = Field(default_factory=list)
    unchanged: list[dict[str, Any]] = Field(default_factory=list)

    @property
    def summary(self) -> dict[str, int]:
        return {
            "added_count": len(self.added),
            "modified_count": len(self.modified),
            "unchanged_count": len(self.unchanged),
            "total_count": len(self.added) + len(self.modified) + len(self.unchanged),
        }


class DeltaSyncEngine:
    """
    Computes change delta streams by diffing incoming record content hashes against target state store.
    """

    def __init__(self) -> None:
        self._target_state_hashes: dict[str, str] = {}  # entity_id -> content_hash

    def set_target_state(self, entity_id: str, content_hash: str) -> None:
        """Register existing target state fingerprint."""
        self._target_state_hashes[str(entity_id)] = content_hash

    def compute_content_hash(self, record: dict[str, Any]) -> str:
        """Compute content hash excluding metadata fields."""
        clean = {k: str(v) for k, v in sorted(record.items()) if not k.startswith("_")}
        serialized = json.dumps(clean, sort_keys=True)
        return hashlib.sha256(serialized.encode("utf-8")).hexdigest()

    def compute_delta(self, records: list[dict[str, Any]], entity_id_field: str = "id") -> DeltaSyncStream:
        """
        Categorize incoming records into added, modified, and unchanged delta streams.

        :param records: List of incoming record dictionaries.
        :param entity_id_field: Field name used as entity primary key.
        :return: DeltaSyncStream instance.
        """
        delta = DeltaSyncStream()

        for rec in records:
            entity_id = str(rec.get(entity_id_field, ""))
            curr_hash = self.compute_content_hash(rec)

            if not entity_id or entity_id not in self._target_state_hashes:
                delta.added.append(rec)
                if entity_id:
                    self._target_state_hashes[entity_id] = curr_hash
            else:
                prev_hash = self._target_state_hashes[entity_id]
                if curr_hash != prev_hash:
                    delta.modified.append(rec)
                    self._target_state_hashes[entity_id] = curr_hash
                else:
                    delta.unchanged.append(rec)

        return delta
