"""
Database Incremental Synchronization Manager.
"""

import logging
from typing import Any, Optional

from app.services.integration.connectors.db.config import IncrementalSyncConfig
from app.services.integration.connectors.db.dialects import DatabaseDialectStrategy

logger = logging.getLogger(__name__)


class IncrementalSyncManager:
    """
    Manages state, SQL query generation, and watermark tracking for incremental database syncs.
    """

    def __init__(self, config: IncrementalSyncConfig, dialect_strategy: DatabaseDialectStrategy) -> None:
        self.config = config
        self.dialect_strategy = dialect_strategy
        self.last_watermark = config.last_watermark_value

    def prepare_sync_query(
        self,
        table_name: str,
        select_columns: Optional[list[str]] = None,
        custom_watermark: Optional[Any] = None,
    ) -> tuple[str, list[Any]]:
        """
        Construct parameterized incremental SQL query and parameter tuple/list.

        :param table_name: Database table name.
        :param select_columns: Optional explicit list of column names to select.
        :param custom_watermark: Optional override for current watermark baseline value.
        :return: Tuple of (SQL string, parameter values list).
        """
        watermark_val = custom_watermark if custom_watermark is not None else self.last_watermark
        if watermark_val is None:
            # Baseline zero value fallback depending on watermark type
            watermark_val = "1970-01-01T00:00:00Z" if self.config.watermark_type == "datetime" else 0

        sql, param_names = self.dialect_strategy.build_incremental_query(
            table_name=table_name,
            watermark_col=self.config.watermark_column,
            select_columns=select_columns,
        )

        params = [watermark_val, self.config.batch_limit]
        return sql, params

    def update_watermark_from_records(self, records: list[dict[str, Any]]) -> Optional[Any]:
        """
        Inspect extracted record set, update high-watermark checkpoint value, and return new watermark.

        :param records: List of record dictionary objects returned from SQL fetch.
        :return: Updated high-watermark value or previous watermark if no new records.
        """
        if not records:
            return self.last_watermark

        col_name = self.config.watermark_column

        # Find max watermark value present in fetched records
        watermarks = [rec[col_name] for rec in records if col_name in rec and rec[col_name] is not None]
        if not watermarks:
            return self.last_watermark

        max_watermark = max(watermarks)
        self.last_watermark = max_watermark
        logger.info("Updated incremental sync watermark for column '%s' to '%s'", col_name, max_watermark)
        return self.last_watermark
