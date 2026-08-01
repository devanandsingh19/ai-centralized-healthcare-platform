"""
Lookup Tables and Vocabulary Code Mapping Engine.
"""

import logging
from typing import Any, Optional

from app.services.integration.transformation.config import CodeMappingConfig, LookupTableConfig

logger = logging.getLogger(__name__)


class CodeMapper:
    """
    Translates local clinical codes, gender codes, or status flags to standardized canonical representations.
    """

    @classmethod
    def map_code(cls, value: Any, config: CodeMappingConfig) -> Any:
        """
        Map a single code value using configured mapping dictionary.

        :param value: Input source code.
        :param config: CodeMappingConfig payload.
        :return: Standardized code or fallback default.
        """
        if value is None:
            return config.default_value

        str_key = str(value).strip()

        # Direct match
        if str_key in config.mapping_dict:
            return config.mapping_dict[str_key]

        # Case-insensitive match
        for k, v in config.mapping_dict.items():
            if k.lower() == str_key.lower():
                return v

        logger.debug("Code '%s' not found in code mapping dict for field '%s'. Using fallback '%s'.", value, config.source_field, config.default_value)
        return config.default_value if config.default_value is not None else value


class LookupTableManager:
    """
    Manages lookup table references and maps foreign keys or local identifiers to target entity values.
    """

    def __init__(self) -> None:
        self._tables: dict[str, dict[str, Any]] = {}

    def register_table(self, name: str, table_dict: dict[str, Any]) -> None:
        """Register a named lookup dictionary."""
        self._tables[name] = table_dict
        logger.info("Registered lookup table '%s' with %d entries", name, len(table_dict))

    def lookup_value(self, value: Any, config: LookupTableConfig) -> Any:
        """
        Look up a value in registered lookup tables or inline configuration table.

        :param value: Key to lookup.
        :param config: LookupTableConfig payload.
        :return: Looked up value or default fallback.
        """
        if value is None:
            return config.default_value

        lookup_dict = config.table_dict or self._tables.get(config.lookup_name, {})
        str_key = str(value).strip()

        if str_key in lookup_dict:
            return lookup_dict[str_key]

        return config.default_value if config.default_value is not None else value
