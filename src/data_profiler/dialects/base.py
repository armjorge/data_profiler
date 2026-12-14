"""What every SQL language folder provides."""

from __future__ import annotations

from typing import Literal, Protocol, Sequence

from data_profiler.tables import TableRef, TableSpec

Mode = Literal["safe", "not_safe"]
MODES: tuple[Mode, ...] = ("safe", "not_safe")

PROFILE_COLUMNS = (
    "db",
    "schema",
    "table",
    "mode",
    "metric_name",
    "column_name",
    "metric_value",
)
VARIATION_COLUMNS = ("table_name", "column_name", "is_variable")


class Dialect(Protocol):
    name: str
    label: str

    def quote_identifier(self, name: str) -> str: ...

    def qualified_name(self, ref: TableRef) -> str: ...

    def simple_checks(self, ref: TableRef, keys: Sequence[str]) -> str: ...

    def data_profile(self, tables: Sequence[TableSpec], mode: Mode) -> str: ...

    def variations(self, tables: Sequence[TableSpec]) -> str: ...
