"""Compound filters for the Data model view.

Groups of rules are OR'd; rules inside a group are AND'd. Matching ignores case.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from data_profiler.catalog.details import DetailRow

FIELDS = ("database", "schema", "table", "column")
OPERATORS = ("starts_with", "ends_with", "contains", "equals")

_OPERATOR_LABELS = {
    "starts_with": "starts with",
    "ends_with": "ends with",
    "contains": "contains",
    "equals": "equals",
}


@dataclass(frozen=True)
class Rule:
    field: str
    operator: str
    value: str

    def __post_init__(self) -> None:
        field = self.field.strip().lower()
        operator = self.operator.strip().lower().replace(" ", "_")
        if field not in FIELDS:
            raise ValueError(f"Unknown filter field '{self.field}'")
        if operator not in OPERATORS:
            raise ValueError(f"Unknown filter operator '{self.operator}'")
        object.__setattr__(self, "field", field)
        object.__setattr__(self, "operator", operator)
        object.__setattr__(self, "value", str(self.value))

    @property
    def label(self) -> str:
        return f"{self.field} {_OPERATOR_LABELS[self.operator]} {self.value}"


def _haystack(row: DetailRow, field: str) -> str:
    if field == "database":
        return (row.database_name or "").lower()
    if field == "schema":
        return (row.schema_name or "").lower()
    if field == "table":
        return row.table_name.lower()
    return row.column_name.lower()


def _matches_rule(row: DetailRow, rule: Rule) -> bool:
    text = _haystack(row, rule.field)
    needle = rule.value.lower()
    if rule.operator == "starts_with":
        return text.startswith(needle)
    if rule.operator == "ends_with":
        return text.endswith(needle)
    if rule.operator == "contains":
        return needle in text
    return text == needle


def _matches_group(row: DetailRow, group: Sequence[Rule]) -> bool:
    return all(_matches_rule(row, rule) for rule in group)


def apply_filters(details: Sequence[DetailRow], groups: Sequence[Sequence[Rule]]) -> list[DetailRow]:
    """Empty groups (or no groups) leave every row visible."""
    active = [group for group in groups if group]
    if not active:
        return list(details)
    return [row for row in details if any(_matches_group(row, group) for group in active)]


def parse_filter_rows(rows: Sequence[object]) -> tuple[list[list[Rule]], list[str]]:
    """Build AND/OR groups from editor rows with keys group, field, operator, value."""
    groups: dict[int, list[Rule]] = {}
    errors: list[str] = []
    for row in rows:
        if hasattr(row, "get"):
            field_raw = row.get("field")
            operator_raw = row.get("operator")
            value_raw = row.get("value")
            group_raw = row.get("group")
        else:
            field_raw = row["field"] if "field" in row else None
            operator_raw = row["operator"] if "operator" in row else None
            value_raw = row["value"] if "value" in row else None
            group_raw = row["group"] if "group" in row else None
        field = str(field_raw or "").strip().lower()
        operator = str(operator_raw or "").strip().lower().replace(" ", "_")
        if value_raw is None or (isinstance(value_raw, float) and value_raw != value_raw):
            value = ""
        else:
            value = str(value_raw)
        if not field and not operator and not value:
            continue
        try:
            group = (
                int(group_raw)
                if group_raw is not None and not (isinstance(group_raw, float) and group_raw != group_raw)
                else 1
            )
            rule = Rule(field, operator, value)
        except (TypeError, ValueError) as error:
            errors.append(str(error))
            continue
        groups.setdefault(group, []).append(rule)
    return [groups[key] for key in sorted(groups)], errors
