"""
Conflict Resolution Engine for Concurrent Entity Updates.
"""

import logging
from datetime import datetime
from typing import Any

from app.services.integration.sync.config import ConflictStrategy
from app.services.integration.transformation.dates import DateConverter

logger = logging.getLogger(__name__)


class ConflictResolver:
    """
    Resolves data version and update conflicts between source hospital data and target platform data.
    """

    @classmethod
    def resolve_conflict(
        cls,
        source_record: dict[str, Any],
        target_record: dict[str, Any],
        strategy: ConflictStrategy = ConflictStrategy.TIMESTAMP_WINS,
        timestamp_field: str = "updated_at",
    ) -> tuple[dict[str, Any], str]:
        """
        Resolve data conflict between source and target record dictionaries.

        :param source_record: Incoming source record.
        :param target_record: Existing target record.
        :param strategy: Conflict resolution strategy.
        :param timestamp_field: Timestamp field name for TIMESTAMP_WINS.
        :return: Tuple of (winning record dictionary, resolution status summary string).
        """
        if strategy == ConflictStrategy.SOURCE_WINS:
            return source_record, "resolved_source_wins"

        if strategy == ConflictStrategy.TARGET_WINS:
            return target_record, "resolved_target_wins"

        if strategy == ConflictStrategy.TIMESTAMP_WINS:
            src_ts_val = source_record.get(timestamp_field)
            tgt_ts_val = target_record.get(timestamp_field)

            src_dt = DateConverter.parse_datetime(src_ts_val) if src_ts_val else None
            tgt_dt = DateConverter.parse_datetime(tgt_ts_val) if tgt_ts_val else None

            if src_dt and tgt_dt:
                if src_dt >= tgt_dt:
                    return source_record, "resolved_timestamp_source_wins"
                else:
                    return target_record, "resolved_timestamp_target_wins"

            # Fallback to source wins if timestamps missing
            return source_record, "resolved_timestamp_fallback_source_wins"

        if strategy == ConflictStrategy.MANUAL_FLAG:
            flagged = dict(source_record)
            flagged["_conflict_detected"] = True
            flagged["_target_snapshot"] = dict(target_record)
            return flagged, "flagged_manual_review"

        return source_record, "resolved_default_source_wins"
