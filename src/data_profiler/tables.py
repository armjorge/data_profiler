"""Table locations and the per-table inputs the SQL builders work from."""

from __future__ import annotations

from dataclasses import dataclass


class TablePathError(ValueError):
    pass


@dataclass(frozen=True, order=True)
class TableRef:
    database: str | None
    schema: str | None
    table: str

    @property
    def full_path(self) -> str:
        return ".".join(part for part in (self.database, self.schema, self.table) if part)

    @property
    def parts(self) -> tuple[str, ...]:
        return tuple(part for part in (self.database, self.schema, self.table) if part)


@dataclass(frozen=True)
class TableSpec:
    ref: TableRef
    keys: tuple[str, ...]
    columns: tuple[str, ...]

    @property
    def non_key_columns(self) -> tuple[str, ...]:
        keys = set(self.keys)
        return tuple(column for column in self.columns if column not in keys)


def _clean(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text or text.lower() == "nan":
        return None
    return text


def parse_table_path(
    table: object,
    database: object = None,
    schema: object = None,
) -> TableRef:
    """Accept `db.schema.table`, `schema.table`, or a bare table with separate parts."""
    table_text = _clean(table)
    database_text = _clean(database)
    schema_text = _clean(schema)
    if table_text is None:
        raise TablePathError("table is required")

    parts = [part.strip() for part in table_text.split(".")]
    if any(not part for part in parts) or len(parts) > 3:
        raise TablePathError(f"'{table_text}' is not a valid table path")

    if len(parts) == 1:
        return TableRef(database_text, schema_text, parts[0])

    parsed_database = parts[0] if len(parts) == 3 else None
    parsed_schema = parts[-2]
    if database_text and parsed_database and database_text != parsed_database:
        raise TablePathError(
            f"database '{database_text}' does not match '{table_text}'"
        )
    if schema_text and schema_text != parsed_schema:
        raise TablePathError(f"schema '{schema_text}' does not match '{table_text}'")
    return TableRef(parsed_database or database_text, parsed_schema, parts[-1])
