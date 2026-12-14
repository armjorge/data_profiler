"""Case 1 in Snowflake: total rows, unique rows, and distinct given keys."""

from __future__ import annotations

from typing import Sequence

from data_profiler.dialects.snowflake.quoting import (
    qualified_name,
    quote_alias,
    quote_identifier,
)
from data_profiler.tables import TableRef


def simple_checks(ref: TableRef, keys: Sequence[str]) -> str:
    table = qualified_name(ref)
    key_list = ", ".join(quote_identifier(key) for key in keys)
    name = quote_alias("metric_name")
    value = quote_alias("metric_value")
    return f"""SELECT {name}, {value}
FROM (
    SELECT 1 AS metric_order, 'Total rows' AS {name}, COUNT(*) AS {value} FROM {table}
    UNION ALL
    SELECT 2 AS metric_order, 'Unique rows' AS {name}, COUNT(*) AS {value} FROM (SELECT DISTINCT * FROM {table}) AS distinct_rows
    UNION ALL
    SELECT 3 AS metric_order, 'a given pks' AS {name}, COUNT(*) AS {value} FROM (SELECT DISTINCT {key_list} FROM {table}) AS distinct_keys
) AS checks
ORDER BY metric_order;
"""
