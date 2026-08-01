"""
SQL Dialect Strategies for PostgreSQL, MySQL, SQL Server, and Oracle.
"""

from abc import ABC, abstractmethod
from typing import Any, Union

from app.services.integration.connectors.db.config import DatabaseDialect


class DatabaseDialectStrategy(ABC):
    """Abstract Strategy for database dialect-specific SQL formatting and features."""

    @property
    @abstractmethod
    def dialect(self) -> DatabaseDialect:
        """Return the dialect type enum."""
        pass

    @property
    @abstractmethod
    def ping_query(self) -> str:
        """SQL query statement used for connection health pings."""
        pass

    @property
    @abstractmethod
    def version_query(self) -> str:
        """SQL query statement used to retrieve server engine version."""
        pass

    @abstractmethod
    def quote_identifier(self, identifier: str) -> str:
        """Quote a schema, table, or column identifier for this SQL dialect."""
        pass

    @abstractmethod
    def format_parameter_placeholder(self, index: int, name: str = "") -> str:
        """Format bind variable parameter placeholder (e.g. $1, %s, :1)."""
        pass

    @abstractmethod
    def build_incremental_query(
        self,
        table_name: str,
        watermark_col: str,
        select_columns: list[str] = None,
    ) -> tuple[str, list[str]]:
        """
        Build dialect-specific parameterized incremental sync SQL query.

        :return: Tuple of (SQL query string, parameter placeholder name list).
        """
        pass


class PostgresDialect(DatabaseDialectStrategy):
    """PostgreSQL SQL Dialect Strategy."""

    @property
    def dialect(self) -> DatabaseDialect:
        return DatabaseDialect.POSTGRES

    @property
    def ping_query(self) -> str:
        return "SELECT 1;"

    @property
    def version_query(self) -> str:
        return "SELECT version();"

    def quote_identifier(self, identifier: str) -> str:
        clean = identifier.replace('"', '""')
        return f'"{clean}"'

    def format_parameter_placeholder(self, index: int, name: str = "") -> str:
        return f"${index}"

    def build_incremental_query(
        self,
        table_name: str,
        watermark_col: str,
        select_columns: list[str] = None,
    ) -> tuple[str, list[str]]:
        cols = ", ".join(self.quote_identifier(c) for c in select_columns) if select_columns else "*"
        tbl = self.quote_identifier(table_name)
        col = self.quote_identifier(watermark_col)
        sql = f"SELECT {cols} FROM {tbl} WHERE {col} > $1 ORDER BY {col} ASC LIMIT $2;"
        return sql, ["watermark", "limit"]


class MysqlDialect(DatabaseDialectStrategy):
    """MySQL SQL Dialect Strategy."""

    @property
    def dialect(self) -> DatabaseDialect:
        return DatabaseDialect.MYSQL

    @property
    def ping_query(self) -> str:
        return "SELECT 1;"

    @property
    def version_query(self) -> str:
        return "SELECT VERSION();"

    def quote_identifier(self, identifier: str) -> str:
        clean = identifier.replace("`", "``")
        return f"`{clean}`"

    def format_parameter_placeholder(self, index: int, name: str = "") -> str:
        return "%s"

    def build_incremental_query(
        self,
        table_name: str,
        watermark_col: str,
        select_columns: list[str] = None,
    ) -> tuple[str, list[str]]:
        cols = ", ".join(self.quote_identifier(c) for c in select_columns) if select_columns else "*"
        tbl = self.quote_identifier(table_name)
        col = self.quote_identifier(watermark_col)
        sql = f"SELECT {cols} FROM {tbl} WHERE {col} > %s ORDER BY {col} ASC LIMIT %s;"
        return sql, ["watermark", "limit"]


class MssqlDialect(DatabaseDialectStrategy):
    """Microsoft SQL Server SQL Dialect Strategy."""

    @property
    def dialect(self) -> DatabaseDialect:
        return DatabaseDialect.MSSQL

    @property
    def ping_query(self) -> str:
        return "SELECT 1;"

    @property
    def version_query(self) -> str:
        return "SELECT @@VERSION;"

    def quote_identifier(self, identifier: str) -> str:
        clean = identifier.replace("]", "]]")
        return f"[{clean}]"

    def format_parameter_placeholder(self, index: int, name: str = "") -> str:
        return f":{index}"

    def build_incremental_query(
        self,
        table_name: str,
        watermark_col: str,
        select_columns: list[str] = None,
    ) -> tuple[str, list[str]]:
        cols = ", ".join(self.quote_identifier(c) for c in select_columns) if select_columns else "*"
        tbl = self.quote_identifier(table_name)
        col = self.quote_identifier(watermark_col)
        sql = f"SELECT TOP (:2) {cols} FROM {tbl} WHERE {col} > :1 ORDER BY {col} ASC;"
        return sql, ["watermark", "limit"]


class OracleDialect(DatabaseDialectStrategy):
    """Oracle SQL Dialect Strategy."""

    @property
    def dialect(self) -> DatabaseDialect:
        return DatabaseDialect.ORACLE

    @property
    def ping_query(self) -> str:
        return "SELECT 1 FROM DUAL;"

    @property
    def version_query(self) -> str:
        return "SELECT banner FROM v$version WHERE ROWNUM = 1;"

    def quote_identifier(self, identifier: str) -> str:
        clean = identifier.replace('"', '""')
        return f'"{clean.upper()}"'

    def format_parameter_placeholder(self, index: int, name: str = "") -> str:
        return f":{index}"

    def build_incremental_query(
        self,
        table_name: str,
        watermark_col: str,
        select_columns: list[str] = None,
    ) -> tuple[str, list[str]]:
        cols = ", ".join(self.quote_identifier(c) for c in select_columns) if select_columns else "*"
        tbl = self.quote_identifier(table_name)
        col = self.quote_identifier(watermark_col)
        sql = f"SELECT {cols} FROM {tbl} WHERE {col} > :1 ORDER BY {col} ASC FETCH FIRST :2 ROWS ONLY;"
        return sql, ["watermark", "limit"]


def get_dialect_strategy(dialect: Union[str, DatabaseDialect]) -> DatabaseDialectStrategy:
    """
    Factory function returning the SQL dialect strategy for a given dialect identifier.

    :param dialect: DatabaseDialect enum or string.
    :return: Concrete DatabaseDialectStrategy instance.
    """
    str_dialect = dialect.value if isinstance(dialect, DatabaseDialect) else str(dialect)

    mapping = {
        DatabaseDialect.POSTGRES.value: PostgresDialect,
        DatabaseDialect.MYSQL.value: MysqlDialect,
        DatabaseDialect.MSSQL.value: MssqlDialect,
        DatabaseDialect.ORACLE.value: OracleDialect,
    }

    strategy_cls = mapping.get(str_dialect)
    if not strategy_cls:
        valid = ", ".join(mapping.keys())
        raise ValueError(f"Unsupported database dialect '{dialect}'. Supported dialects: {valid}")

    return strategy_cls()
