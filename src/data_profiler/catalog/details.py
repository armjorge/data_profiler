"""Column details in `data_model_details`, with history.

A detail row is identified by its `attribute_pk`, a hash of the model, table
path, and column name compared without case. A change deactivates the active row
with that key and inserts the new values. Foreign keys live in
`data_model_relations` (see `relations.py`), not on the detail row.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, fields, replace
from typing import Iterable, Sequence

from data_profiler.catalog.connection import Catalog
from data_profiler.catalog.models import now_gmt6
from data_profiler.tables import TableRef, TableSpec

TEXT_FIELDS = (
    "column_description",
    "column_type",
)

_KEY_SEPARATOR = "\x1f"


def attribute_key(
    data_model_id: str,
    database: str | None,
    schema: str | None,
    table: str,
    column: str,
) -> str:
    parts = [data_model_id, *((part or "").strip().lower() for part in (database, schema, table, column))]
    return hashlib.sha256(_KEY_SEPARATOR.join(parts).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class DetailRow:
    table_name: str
    column_name: str
    database_name: str | None = None
    schema_name: str | None = None
    column_description: str | None = None
    column_type: str | None = None
    is_pk: bool | None = None
    column_order: int | None = None
    attribute_pk: str | None = None

    @property
    def ref(self) -> TableRef:
        return TableRef(self.database_name, self.schema_name, self.table_name)

    @property
    def identity(self) -> tuple[str | None, str | None, str, str]:
        return (self.database_name, self.schema_name, self.table_name, self.column_name)

    @property
    def label(self) -> str:
        return f"{self.ref.full_path}.{self.column_name}"

    def key(self, data_model_id: str) -> str:
        return attribute_key(data_model_id, *self.identity)

    def values(self) -> tuple:
        return tuple(getattr(self, field.name) for field in fields(self))


@dataclass
class SaveResult:
    inserted: int = 0
    unchanged: int = 0
    rejected: list[tuple[DetailRow, str]] | None = None

    def __post_init__(self) -> None:
        if self.rejected is None:
            self.rejected = []


_COLUMNS = (
    "database_name, schema_name, table_name, column_name, column_description, column_type, "
    "is_pk, column_order, attribute_pk"
)
HISTORY_COLUMNS = (
    "database_name", "schema_name", "table_name", "column_name", "column_description",
    "column_type", "is_pk", "is_fk", "reference_table", "reference_column", "column_order",
    "is_active", "load_date",
)


def list_details(catalog: Catalog, data_model_id: str) -> list[DetailRow]:
    rows = catalog.connection.execute(
        f"""
        SELECT {_COLUMNS}
        FROM {catalog.table("data_model_details")}
        WHERE is_active AND data_model_id = ?
        ORDER BY column_order, database_name, schema_name, table_name, column_name
        """,
        [data_model_id],
    ).fetchall()
    return [
        DetailRow(
            database_name=row[0],
            schema_name=row[1],
            table_name=row[2],
            column_name=row[3],
            column_description=row[4],
            column_type=row[5],
            is_pk=row[6],
            column_order=row[7],
            attribute_pk=row[8],
        )
        for row in rows
    ]


def history(catalog: Catalog, data_model_id: str) -> list[tuple]:
    """Every version, including the foreign-key fields stored before relationships."""
    return catalog.connection.execute(
        f"""
        SELECT {", ".join(HISTORY_COLUMNS)}
        FROM {catalog.table("data_model_details")}
        WHERE data_model_id = ?
        ORDER BY load_date, is_active
        """,
        [data_model_id],
    ).fetchall()


def _clean_text(value: str | None) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _normalize(row: DetailRow) -> DetailRow:
    return replace(
        row,
        database_name=_clean_text(row.database_name),
        schema_name=_clean_text(row.schema_name),
        table_name=str(row.table_name).strip(),
        column_name=str(row.column_name).strip(),
        **{name: _clean_text(getattr(row, name)) for name in TEXT_FIELDS},
    )


def _merge(incoming: DetailRow, current: DetailRow | None, keep_empty: bool) -> DetailRow:
    """With keep_empty, a field left empty keeps the current value instead of clearing it."""
    if current is not None and keep_empty:
        updates = {
            name: getattr(current, name)
            for name in (*TEXT_FIELDS, "is_pk")
            if getattr(incoming, name) is None
        }
        incoming = replace(incoming, **updates)
    return replace(
        incoming,
        is_pk=bool(incoming.is_pk),
        column_order=current.column_order if current is not None else incoming.column_order,
    )


def resolve_reference_table(
    reference: str, tables: Iterable[TableRef]
) -> tuple[TableRef | None, str | None]:
    """Match a reference by full path, by its trailing parts, or by table name alone."""
    wanted = reference.strip().lower()
    matches = [
        ref
        for ref in tables
        if ref.full_path.lower() == wanted or ref.full_path.lower().endswith("." + wanted)
    ]
    if not matches:
        return None, f"reference_table '{reference}' is not a table of this model"
    if len(matches) > 1:
        names = ", ".join(sorted(ref.full_path for ref in matches))
        return None, f"reference_table '{reference}' matches several tables: {names}"
    return matches[0], None


def save_details(
    catalog: Catalog,
    data_model_id: str,
    rows: Sequence[DetailRow],
    keep_empty: bool = False,
) -> SaveResult:
    """Save rows as history. Rows that did not change add nothing."""
    current = {row.attribute_pk: row for row in list_details(catalog, data_model_id)}
    next_order = max((row.column_order or 0 for row in current.values()), default=0) + 1

    prepared: dict[str, DetailRow] = {}
    for raw in rows:
        row = _normalize(raw)
        key = row.key(data_model_id)
        merged = replace(_merge(row, current.get(key), keep_empty), attribute_pk=key)
        if merged.column_order is None:
            merged = replace(merged, column_order=next_order)
            next_order += 1
        prepared[key] = merged

    result = SaveResult()
    changed: list[DetailRow] = []
    for key, row in prepared.items():
        existing = current.get(key)
        if existing is not None and existing.values() == row.values():
            result.unchanged += 1
            continue
        changed.append(row)

    if not changed:
        return result

    stamp = now_gmt6()
    connection = catalog.connection
    table = catalog.table("data_model_details")
    connection.execute("BEGIN TRANSACTION")
    try:
        for row in changed:
            connection.execute(
                f"""
                UPDATE {table}
                SET is_active = FALSE, load_date = ?
                WHERE is_active AND data_model_id = ? AND attribute_pk = ?
                """,
                [stamp, data_model_id, row.attribute_pk],
            )
            connection.execute(
                f"""
                INSERT INTO {table} (data_model_id, {_COLUMNS}, is_active, load_date)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, TRUE, ?)
                """,
                [
                    data_model_id,
                    row.database_name,
                    row.schema_name,
                    row.table_name,
                    row.column_name,
                    row.column_description,
                    row.column_type,
                    row.is_pk,
                    row.column_order,
                    row.attribute_pk,
                    stamp,
                ],
            )
        connection.execute("COMMIT")
    except Exception:
        connection.execute("ROLLBACK")
        raise
    result.inserted = len(changed)
    return result


def deactivate_table(catalog: Catalog, data_model_id: str, ref: TableRef) -> int:
    """Deactivate every active column of `ref`. History rows are kept."""
    stamp = now_gmt6()
    table = catalog.table("data_model_details")
    params = [
        data_model_id,
        (ref.database or "").lower(),
        (ref.schema or "").lower(),
        ref.table.lower(),
    ]
    where = """
        is_active
        AND data_model_id = ?
        AND lower(coalesce(database_name, '')) = ?
        AND lower(coalesce(schema_name, '')) = ?
        AND lower(table_name) = ?
    """
    count = catalog.connection.execute(
        f"SELECT COUNT(*) FROM {table} WHERE {where}", params
    ).fetchone()[0]
    if count:
        catalog.connection.execute(
            f"UPDATE {table} SET is_active = FALSE, load_date = ? WHERE {where}",
            [stamp, *params],
        )
    return int(count)


def model_tables(details: Sequence[DetailRow]) -> list[TableSpec]:
    """Active details grouped per table, keys and columns in model order."""
    grouped: dict[TableRef, list[DetailRow]] = {}
    for row in sorted(details, key=lambda detail: detail.column_order or 0):
        grouped.setdefault(row.ref, []).append(row)
    return [
        TableSpec(
            ref,
            keys=tuple(row.column_name for row in rows if row.is_pk),
            columns=tuple(row.column_name for row in rows),
        )
        for ref, rows in sorted(grouped.items(), key=lambda item: item[0].full_path.lower())
    ]
