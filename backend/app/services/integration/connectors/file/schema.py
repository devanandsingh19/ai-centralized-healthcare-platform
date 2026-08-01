"""
Automatic Schema Detector for Tabular and Record File Ingestion.
"""

import re
import uuid
from datetime import datetime
from typing import Any, Optional

from app.services.integration.connectors.file.config import DetectedSchema, SchemaField


class SchemaDetector:
    """
    Infers schema metadata (data types, column names, nullability, sample values) from raw sample records.
    """

    DATETIME_REGEX = re.compile(
        r"^\d{4}-\d{2}-\d{2}([ T]\d{2}:\d{2}(:\d{2})?(\.\d+)?(Z|[+-]\d{2}:?\d{2})?)?$"
    )

    @classmethod
    def infer_type(cls, val: Any) -> str:
        """Infer statistical data type for a single scalar value."""
        if val is None or val == "":
            return "unknown"

        if isinstance(val, bool):
            return "boolean"
        if isinstance(val, int):
            return "integer"
        if isinstance(val, float):
            return "float"
        if isinstance(val, (datetime,)):
            return "datetime"
        if isinstance(val, (uuid.UUID,)):
            return "uuid"

        val_str = str(val).strip()
        if not val_str:
            return "unknown"

        if val_str.lower() in ("true", "false", "yes", "no"):
            return "boolean"

        try:
            int(val_str)
            return "integer"
        except ValueError:
            pass

        try:
            float(val_str)
            return "float"
        except ValueError:
            pass

        try:
            uuid.UUID(val_str)
            return "uuid"
        except ValueError:
            pass

        if cls.DATETIME_REGEX.match(val_str):
            return "datetime"

        return "string"

    @classmethod
    def detect_schema(
        cls,
        records: list[dict[str, Any]],
        delimiter: Optional[str] = None,
        root_element: Optional[str] = None,
    ) -> DetectedSchema:
        """
        Analyze record samples and return a DetectedSchema.

        :param records: List of record dictionary samples.
        :param delimiter: Delimiter used if CSV.
        :param root_element: Root element tag if XML.
        :return: DetectedSchema instance.
        """
        if not records:
            return DetectedSchema(
                fields=[],
                total_columns=0,
                sample_rows_analyzed=0,
                delimiter_used=delimiter,
                root_element=root_element,
            )

        # Collect unique field names maintaining order
        all_fields: list[str] = []
        for rec in records:
            for key in rec.keys():
                if key not in all_fields:
                    all_fields.append(key)

        schema_fields: list[SchemaField] = []
        for field in all_fields:
            type_counts: dict[str, int] = {}
            has_null = False
            samples: list[Any] = []

            for rec in records:
                val = rec.get(field)
                if val is None or val == "":
                    has_null = True
                    continue

                if len(samples) < 3 and val not in samples:
                    samples.append(val)

                inferred = cls.infer_type(val)
                type_counts[inferred] = type_counts.get(inferred, 0) + 1

            # Determine dominant non-string data type or fallback to string
            dominant_type = "string"
            if type_counts:
                # Remove unknown
                type_counts.pop("unknown", None)
                if type_counts:
                    dominant_type = max(type_counts, key=type_counts.get)

            schema_fields.append(
                SchemaField(
                    name=field,
                    data_type=dominant_type,
                    nullable=has_null,
                    sample_values=samples,
                )
            )

        return DetectedSchema(
            fields=schema_fields,
            total_columns=len(schema_fields),
            sample_rows_analyzed=len(records),
            delimiter_used=delimiter,
            root_element=root_element,
        )
