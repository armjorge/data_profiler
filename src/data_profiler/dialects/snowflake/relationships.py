"""Snowflake relationship query: one row per key with its result and kind of join."""

from __future__ import annotations

from typing import Sequence

from data_profiler.dialects import relationship_shape
from data_profiler.dialects.snowflake.quoting import qualified_name, quote_alias, quote_identifier
from data_profiler.tables import TableRef


def relationship_sql(
    fact: TableRef,
    fact_columns: Sequence[str],
    dimension: TableRef,
    dimension_columns: Sequence[str],
    label: str,
) -> str:
    return relationship_shape.render(
        fact,
        fact_columns,
        dimension,
        dimension_columns,
        label,
        qualified_name,
        quote_identifier,
        quote_alias,
    )
