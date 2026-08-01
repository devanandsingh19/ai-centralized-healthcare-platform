"""
Database Read-Only Security Guardrails and Query Validator.
"""

import re
from typing import ClassVar


class ReadOnlyViolationError(ValueError):
    """Raised when a non-read-only or mutating SQL query attempt is detected."""

    pass


class ReadOnlyQueryValidator:
    """
    Validates SQL queries to strictly enforce read-only data selection.

    Protects external hospital databases against accidental or malicious writes.
    """

    # Forbidden SQL keywords that indicate database mutation, DDL, DCL, or execution of stored procedures
    FORBIDDEN_KEYWORDS: ClassVar[set[str]] = {
        "INSERT",
        "UPDATE",
        "DELETE",
        "DROP",
        "ALTER",
        "CREATE",
        "TRUNCATE",
        "EXEC",
        "EXECUTE",
        "MERGE",
        "CALL",
        "GRANT",
        "REVOKE",
        "REPLACE",
        "UPSERT",
        "VACUUM",
        "COPY",
        "LOAD",
        "INTO",
        "LOCK",
        "REINDEX",
        "SHUTDOWN",
    }

    @classmethod
    def strip_comments(cls, sql: str) -> str:
        """Strip single-line and multi-line comments from SQL text."""
        # Strip block comments /* ... */
        sql_no_block = re.sub(r"/\*.*?\*/", " ", sql, flags=re.DOTALL)
        # Strip single-line comments -- ...
        sql_no_comments = re.sub(r"--.*$", " ", sql_no_block, flags=re.MULTILINE)
        return sql_no_comments.strip()

    @classmethod
    def validate_query(cls, sql: str) -> str:
        """
        Validate that a SQL statement is strictly read-only (SELECT / WITH ... SELECT).

        :param sql: Raw SQL query string.
        :return: Sanitized SQL string.
        :raises ReadOnlyViolationError: If SQL contains forbidden keywords or multi-statement write injection.
        """
        if not sql or not sql.strip():
            raise ReadOnlyViolationError("SQL query string cannot be empty.")

        clean_sql = cls.strip_comments(sql).strip()

        # Reject multi-statement queries (semicolons separating multiple commands)
        statements = [stmt.strip() for stmt in clean_sql.split(";") if stmt.strip()]
        if len(statements) > 1:
            raise ReadOnlyViolationError("Multi-statement SQL execution is forbidden for security.")

        query_to_check = statements[0] if statements else clean_sql

        # Extract words for keyword inspection
        words = set(re.findall(r"\b[A-Za-z_]+\b", query_to_check.upper()))

        # Check for forbidden keywords
        forbidden_found = words.intersection(cls.FORBIDDEN_KEYWORDS)
        if forbidden_found:
            forbidden_list = ", ".join(sorted(forbidden_found))
            raise ReadOnlyViolationError(
                f"Security violation: Query contains forbidden mutation keyword(s): {forbidden_list}. "
                "Only read-only SELECT queries are permitted."
            )

        # Enforce that query starts with SELECT or WITH
        first_word = query_to_check.split()[0].upper()
        if first_word not in ("SELECT", "WITH", "EXPLAIN"):
            raise ReadOnlyViolationError(
                f"Security violation: Query must begin with SELECT or WITH statement. Received: '{first_word}'."
            )

        return clean_sql
