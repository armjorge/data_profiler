"""Case 5 in Redshift: which non-key columns vary within the key.

`is_variable` is true when the column has one value in every key group, as
written in pains/5-data-profile-analysis.md.
"""

from __future__ import annotations

from typing import Sequence

from data_profiler.dialects.redshift.quoting import qualified_name, quote_alias, quote_identifier
from data_profiler.dialects.sql_text import cte_prefix, string_literal
from data_profiler.tables import TableSpec


def _table_ctes(spec: TableSpec, prefix: str) -> list[str]:
    table = qualified_name(spec.ref)
    keys = ", ".join(quote_identifier(key) for key in spec.keys)
    tested = spec.non_key_columns
    checks = ",\n        ".join(
        f"COUNT(DISTINCT COALESCE(CAST({quote_identifier(column)} AS VARCHAR), 'null')) = 1 "
        f"AS {quote_identifier(column)}"
        for column in tested
    )
    aggregates = ",\n        ".join(
        f"bool_and({quote_identifier(column)}) AS {quote_identifier(column)}" for column in tested
    )
    pivots = "\n    UNION ALL\n    ".join(
        f"SELECT {string_literal(spec.ref.full_path)} AS {quote_alias('table_name')}, "
        f"{string_literal(column)} AS {quote_alias('column_name')}, "
        f"{quote_identifier(column)} AS {quote_alias('is_variable')} "
        f"FROM {prefix}_filter_variations"
        for column in tested
    )
    return [
        f"{prefix}_group_variations AS (\n    SELECT\n        {keys},\n        {checks}\n"
        f"    FROM {table}\n    GROUP BY {keys}\n)",
        f"{prefix}_filter_variations AS (\n    SELECT\n        {aggregates}\n"
        f"    FROM {prefix}_group_variations\n)",
        f"{prefix}_pivoted_variations AS (\n    {pivots}\n)",
    ]


def variations(tables: Sequence[TableSpec]) -> str:
    taken: set[str] = set()
    ctes: list[str] = []
    finals: list[str] = []
    for spec in tables:
        if not spec.keys or not spec.non_key_columns:
            continue
        prefix = cte_prefix(spec.ref.table, taken)
        ctes.extend(_table_ctes(spec, prefix))
        finals.append(f"SELECT * FROM {prefix}_pivoted_variations")
    if not finals:
        raise ValueError("no table has both key and non-key columns")
    return "WITH " + ",\n".join(ctes) + "\n" + "\nUNION ALL\n".join(finals) + ";\n"
