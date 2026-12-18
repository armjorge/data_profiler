"""Case 3 in Redshift: entity-integrity metrics, safe and not safe.

Every statement returns `db, schema, table, mode, metric_name, column_name,
metric_value`, one row per metric, for every table in the batch.
"""

from __future__ import annotations

from typing import Sequence

from data_profiler.dialects.base import PROFILE_COLUMNS, Mode
from data_profiler.dialects.redshift.quoting import qualified_name, quote_alias, quote_identifier
from data_profiler.dialects.sql_text import cte_prefix, string_literal
from data_profiler.tables import TableSpec

ROW_ALIAS = "dp_row"


def _metric_row(
    spec: TableSpec, mode: Mode, metric: str, column: str | None, value: str, source: str
) -> str:
    db, schema, table, mode_col, metric_col, column_col, value_col = (
        quote_alias(name) for name in PROFILE_COLUMNS
    )
    column_value = string_literal(column) if column else "CAST(NULL AS VARCHAR)"
    return (
        f"SELECT {string_literal(spec.ref.database or '')} AS {db}, "
        f"{string_literal(spec.ref.schema or '')} AS {schema}, "
        f"{string_literal(spec.ref.table)} AS {table}, "
        f"{string_literal(mode)} AS {mode_col}, "
        f"{string_literal(metric)} AS {metric_col}, "
        f"{column_value} AS {column_col}, "
        f"{value} AS {value_col} FROM {source}"
    )


def _not_safe(spec: TableSpec, prefix: str) -> tuple[list[str], list[str]]:
    table = qualified_name(spec.ref)
    null_counts = "".join(
        f", COUNT(*) - COUNT({quote_identifier(key)}) AS nulls_{index}"
        for index, key in enumerate(spec.keys, start=1)
    )
    ctes = [
        f"{prefix}_total AS (SELECT COUNT(*) AS n FROM {table})",
        f"{prefix}_distinct AS (SELECT COUNT(*) AS n{null_counts} "
        f"FROM (SELECT DISTINCT * FROM {table}) AS distinct_rows)",
    ]
    rows = [
        _metric_row(spec, "not_safe", "total_rows", None, "n", f"{prefix}_total"),
        _metric_row(spec, "not_safe", "unique_rows", None, "n", f"{prefix}_distinct"),
    ]
    if spec.keys:
        key_list = ", ".join(quote_identifier(key) for key in spec.keys)
        ctes.append(
            f"{prefix}_keys AS (SELECT COUNT(*) AS n "
            f"FROM (SELECT DISTINCT {key_list} FROM {table}) AS distinct_keys)"
        )
        rows.append(_metric_row(spec, "not_safe", "pk_uniqueness", None, "n", f"{prefix}_keys"))
        for index, key in enumerate(spec.keys, start=1):
            rows.append(
                _metric_row(spec, "not_safe", "nulls_pk", key, f"nulls_{index}", f"{prefix}_distinct")
            )
    return ctes, rows


def _safe(spec: TableSpec, prefix: str) -> tuple[list[str], list[str]]:
    table = qualified_name(spec.ref)
    columns = [
        "COUNT(*) AS total_rows",
        f"COUNT(DISTINCT hash({ROW_ALIAS})) AS unique_rows",
    ]
    if spec.keys:
        key_list = ", ".join(quote_identifier(key) for key in spec.keys)
        columns.append(f"COUNT(DISTINCT hash({key_list})) AS pk_uniqueness")
        columns.extend(
            f"COUNT(DISTINCT CASE WHEN {quote_identifier(key)} IS NULL "
            f"THEN hash({ROW_ALIAS}) END) AS nulls_{index}"
            for index, key in enumerate(spec.keys, start=1)
        )
    ctes = [f"{prefix}_safe AS (SELECT {', '.join(columns)} FROM {table} AS {ROW_ALIAS})"]
    source = f"{prefix}_safe"
    rows = [
        _metric_row(spec, "safe", "total_rows", None, "total_rows", source),
        _metric_row(spec, "safe", "unique_rows", None, "unique_rows", source),
    ]
    if spec.keys:
        rows.append(_metric_row(spec, "safe", "pk_uniqueness", None, "pk_uniqueness", source))
        rows.extend(
            _metric_row(spec, "safe", "nulls_pk", key, f"nulls_{index}", source)
            for index, key in enumerate(spec.keys, start=1)
        )
    return ctes, rows


def data_profile(tables: Sequence[TableSpec], mode: Mode) -> str:
    build = _safe if mode == "safe" else _not_safe
    taken: set[str] = set()
    ctes: list[str] = []
    rows: list[str] = []
    for spec in tables:
        table_ctes, table_rows = build(spec, cte_prefix(spec.ref.table, taken))
        ctes.extend(table_ctes)
        rows.extend(table_rows)
    return "WITH " + ",\n".join(ctes) + "\n" + "\nUNION ALL\n".join(rows) + ";\n"
