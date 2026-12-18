"""Redshift identifier quoting (PostgreSQL-style double quotes)."""

from __future__ import annotations

from data_profiler.tables import TableRef


def quote_identifier(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def quote_alias(name: str) -> str:
    return quote_identifier(name)


def qualified_name(ref: TableRef) -> str:
    return ".".join(quote_identifier(part) for part in ref.parts)
