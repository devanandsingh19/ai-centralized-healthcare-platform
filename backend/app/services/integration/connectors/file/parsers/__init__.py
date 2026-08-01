"""
Reusable File Format Parsers Subpackage.
"""

from typing import Union

from app.services.integration.connectors.file.config import FileFormat
from app.services.integration.connectors.file.parsers.base import BaseFileParser
from app.services.integration.connectors.file.parsers.csv_parser import CsvFileParser
from app.services.integration.connectors.file.parsers.excel_parser import ExcelFileParser
from app.services.integration.connectors.file.parsers.json_parser import JsonFileParser
from app.services.integration.connectors.file.parsers.xml_parser import XmlFileParser


def get_parser_for_format(file_format: Union[str, FileFormat]) -> BaseFileParser:
    """
    Factory function returning the reusable parser strategy for a given file format.

    :param file_format: FileFormat enum or string identifier (csv, excel, json, xml).
    :return: Concrete BaseFileParser instance.
    """
    fmt_str = file_format.value if isinstance(file_format, FileFormat) else str(file_format).lower()

    # Map builtin types or format strings
    if fmt_str in (FileFormat.CSV.value, "csv_import"):
        return CsvFileParser()
    elif fmt_str in (FileFormat.EXCEL.value, "excel_import"):
        return ExcelFileParser()
    elif fmt_str in (FileFormat.JSON.value, "json_import"):
        return JsonFileParser()
    elif fmt_str in (FileFormat.XML.value, "xml_import"):
        return XmlFileParser()
    else:
        raise ValueError(f"Unsupported file format '{file_format}'. Supported: csv, excel, json, xml.")


__all__ = [
    "BaseFileParser",
    "CsvFileParser",
    "ExcelFileParser",
    "JsonFileParser",
    "XmlFileParser",
    "get_parser_for_format",
]
