"""Text helpers shared by every SQL language folder."""

from __future__ import annotations

import re


def string_literal(value: str | None) -> str:
    if value is None:
        return "NULL"
    return "'" + value.replace("'", "''") + "'"


def cte_prefix(table: str, taken: set[str]) -> str:
    """A CTE name prefix from a table name, unique within one statement."""
    base = re.sub(r"[^0-9A-Za-z_]", "_", table).strip("_").lower() or "t"
    if base[0].isdigit():
        base = f"t_{base}"
    prefix = base
    counter = 2
    while prefix in taken:
        prefix = f"{base}_{counter}"
        counter += 1
    taken.add(prefix)
    return prefix
