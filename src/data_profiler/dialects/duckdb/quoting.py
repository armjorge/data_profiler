"""DuckDB identifier quoting.

DuckDB matches identifiers without regard to case even when they are quoted, so
every name is quoted. That keeps spaces and reserved words valid.
"""

from __future__ import annotations

from data_profiler.tables import TableRef


def quote_identifier(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def quote_alias(name: str) -> str:
    return quote_identifier(name)


def qualified_name(ref: TableRef) -> str:
    return ".".join(quote_identifier(part) for part in ref.parts)
