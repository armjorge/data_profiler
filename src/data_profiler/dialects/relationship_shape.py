"""The relationship query, shared by every SQL language folder.

Each side groups by its key parts read as text. A null part becomes `null_t1`
in the fact and `null_t2` in the dimension, so it never joins and is counted.
The full outer join then gives one row per key with its result and kind of join.
"""

from __future__ import annotations

from typing import Callable, Sequence

from data_profiler.tables import TableRef

FACT_NULL = "null_t1"
DIMENSION_NULL = "null_t2"


def render(
    fact: TableRef,
    fact_columns: Sequence[str],
    dimension: TableRef,
    dimension_columns: Sequence[str],
    label: str,
    qualified_name: Callable[[TableRef], str],
    quote_identifier: Callable[[str], str],
    quote_alias: Callable[[str], str],
) -> str:
    if not fact_columns or len(fact_columns) != len(dimension_columns):
        raise ValueError("a relationship needs the same number of fact and dimension columns")
    keys = [f"k{index}" for index in range(1, len(fact_columns) + 1)]
    positions = ", ".join(str(index) for index in range(1, len(keys) + 1))

    def side(name: str, table: TableRef, columns: Sequence[str], marker: str, rows: str) -> str:
        parts = "".join(
            f"        COALESCE(CAST({quote_identifier(column)} AS VARCHAR), '{marker}') AS {key},\n"
            for column, key in zip(columns, keys)
        )
        return (
            f"{name} AS (\n    SELECT\n{parts}        COUNT(*) AS {rows}\n"
            f"    FROM {qualified_name(table)}\n    GROUP BY {positions}\n)"
        )

    first = keys[0]
    joined = " || '-' || ".join(f"COALESCE(t1.{key}, t2.{key})" for key in keys)
    condition = " AND ".join(f"t1.{key} = t2.{key}" for key in keys)
    comment = " ".join(label.split())
    return (
        f"-- relationship: {comment}\n"
        "WITH "
        + side("t1_keys", fact, fact_columns, FACT_NULL, "t1_rows")
        + ",\n"
        + side("t2_keys", dimension, dimension_columns, DIMENSION_NULL, "t2_rows")
        + "\nSELECT\n"
        f"    {joined} AS {quote_alias('joined_keys')},\n"
        f"    CASE WHEN t1.{first} IS NOT NULL AND t2.{first} IS NOT NULL THEN 'match'\n"
        f"         WHEN t1.{first} IS NOT NULL THEN 'missing dimension'\n"
        f"         ELSE 'unused dimension' END AS {quote_alias('result')},\n"
        f"    COALESCE(t1.t1_rows, 0) AS {quote_alias('t1_rows')},\n"
        f"    COALESCE(t2.t2_rows, 0) AS {quote_alias('t2_rows')},\n"
        f"    CASE WHEN t1.{first} IS NULL OR t2.{first} IS NULL THEN NULL\n"
        "         WHEN t1.t1_rows = 1 AND t2.t2_rows = 1 THEN 'one to one'\n"
        "         WHEN t2.t2_rows = 1 THEN 'one to many'\n"
        "         WHEN t1.t1_rows = 1 THEN 'many to one'\n"
        f"         ELSE 'many to many' END AS {quote_alias('kind_of_join')}\n"
        "FROM t1_keys AS t1\n"
        f"FULL OUTER JOIN t2_keys AS t2 ON {condition};\n"
    )
