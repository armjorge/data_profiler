"""Amazon Redshift SQL (PostgreSQL-compatible quoting and shapes)."""

from __future__ import annotations

from typing import Sequence

from data_profiler.dialects.base import Mode
from data_profiler.dialects.redshift import data_profile, quoting, simple_checks, variations
from data_profiler.tables import TableRef, TableSpec


class RedshiftDialect:
    name = "redshift"
    label = "Redshift"

    def quote_identifier(self, name: str) -> str:
        return quoting.quote_identifier(name)

    def qualified_name(self, ref: TableRef) -> str:
        return quoting.qualified_name(ref)

    def simple_checks(self, ref: TableRef, keys: Sequence[str]) -> str:
        return simple_checks.simple_checks(ref, keys)

    def data_profile(self, tables: Sequence[TableSpec], mode: Mode) -> str:
        return data_profile.data_profile(tables, mode)

    def variations(self, tables: Sequence[TableSpec]) -> str:
        return variations.variations(tables)
