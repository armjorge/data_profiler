"""Relationships in `data_model_relations`, with history.

A relationship is one or more pairs that share a `relationship_id`. Each pair
links a source `attribute_pk` to a target `attribute_pk`. A pair is active only
while its row is active and both columns have an active detail row.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Sequence

from data_profiler.catalog.connection import Catalog
from data_profiler.catalog.details import DetailRow, list_details, resolve_reference_table
from data_profiler.catalog.models import now_gmt6
from data_profiler.tables import TableRef


class LinkError(ValueError):
    pass


@dataclass(frozen=True)
class Link:
    relationship_id: str
    pair_order: int
    source: DetailRow
    target: DetailRow

    @property
    def label(self) -> str:
        return f"{self.source.label} -> {self.target.label}"


@dataclass(frozen=True)
class ReferenceTable:
    ref: TableRef
    columns: tuple[DetailRow, ...]
    relationships: tuple[tuple[str, tuple[Link, ...]], ...]


@dataclass(frozen=True)
class Reference:
    """A foreign key requested by a template row."""

    row_number: int
    source: DetailRow
    table: str | None
    column: str | None


@dataclass
class ImportLinks:
    added: int = 0
    unchanged: int = 0
    rejected: list[tuple[int, str]] = field(default_factory=list)


def _same_table(left: TableRef, right: TableRef) -> bool:
    return left.full_path.lower() == right.full_path.lower()


def list_links(
    catalog: Catalog, data_model_id: str, details: Sequence[DetailRow] | None = None
) -> list[Link]:
    if details is None:
        details = list_details(catalog, data_model_id)
    by_key = {row.attribute_pk: row for row in details}
    rows = catalog.connection.execute(
        f"""
        SELECT relationship_id, pair_order, from_attribute_pk, to_attribute_pk
        FROM {catalog.table("data_model_relations")}
        WHERE is_active AND data_model_id = ?
        ORDER BY relationship_id, pair_order
        """,
        [data_model_id],
    ).fetchall()
    return [
        Link(relationship_id, pair_order, by_key[source], by_key[target])
        for relationship_id, pair_order, source, target in rows
        if source in by_key and target in by_key
    ]


def insert_link(
    catalog: Catalog,
    data_model_id: str,
    relationship_id: str,
    pair_order: int,
    source_pk: str,
    target_pk: str,
) -> None:
    catalog.connection.execute(
        f"""
        INSERT INTO {catalog.table("data_model_relations")}
            (data_model_id, relationship_id, pair_order, from_attribute_pk, to_attribute_pk,
             is_active, load_date)
        VALUES (?, ?, ?, ?, ?, TRUE, ?)
        """,
        [data_model_id, relationship_id, pair_order, source_pk, target_pk, now_gmt6()],
    )


def add_link(
    catalog: Catalog,
    data_model_id: str,
    source_pk: str,
    target_pk: str,
    relationship_id: str | None = None,
) -> Link:
    """Add one pair, to a new relationship or to an existing one. Raises LinkError."""
    details = list_details(catalog, data_model_id)
    by_key = {row.attribute_pk: row for row in details}
    source = by_key.get(source_pk)
    target = by_key.get(target_pk)
    if source is None:
        raise LinkError("The source column is not an active column of this model.")
    if target is None:
        raise LinkError("The reference column is not an active column of this model.")
    if _same_table(source.ref, target.ref):
        raise LinkError(f"{source.label} cannot reference its own table.")

    links = list_links(catalog, data_model_id, details)
    for link in links:
        if link.source.attribute_pk == source_pk and link.target.attribute_pk == target_pk:
            raise LinkError(f"{source.label} is already linked to {target.label}.")

    if relationship_id is None:
        relationship_id = str(uuid.uuid4())
        pair_order = 1
    else:
        pairs = [link for link in links if link.relationship_id == relationship_id]
        if not pairs:
            raise LinkError("That relationship has no active links left.")
        first = pairs[0]
        if not (_same_table(first.source.ref, source.ref) and _same_table(first.target.ref, target.ref)):
            raise LinkError(
                f"That relationship links {first.source.ref.full_path} to "
                f"{first.target.ref.full_path}, not {source.ref.full_path} to {target.ref.full_path}."
            )
        if any(link.source.attribute_pk == source_pk for link in pairs):
            raise LinkError(f"{source.label} is already in that relationship.")
        if any(link.target.attribute_pk == target_pk for link in pairs):
            raise LinkError(f"{target.label} is already in that relationship.")
        pair_order = catalog.connection.execute(
            f"""
            SELECT COALESCE(MAX(pair_order), 0) + 1 FROM {catalog.table("data_model_relations")}
            WHERE data_model_id = ? AND relationship_id = ?
            """,
            [data_model_id, relationship_id],
        ).fetchone()[0]

    insert_link(catalog, data_model_id, relationship_id, pair_order, source_pk, target_pk)
    return Link(relationship_id, pair_order, source, target)


def remove_link(
    catalog: Catalog, data_model_id: str, relationship_id: str, source_pk: str, target_pk: str
) -> None:
    catalog.connection.execute(
        f"""
        UPDATE {catalog.table("data_model_relations")}
        SET is_active = FALSE, load_date = ?
        WHERE is_active AND data_model_id = ? AND relationship_id = ?
          AND from_attribute_pk = ? AND to_attribute_pk = ?
        """,
        [now_gmt6(), data_model_id, relationship_id, source_pk, target_pk],
    )


def picker_options(
    details: Sequence[DetailRow], links: Sequence[Link], source: DetailRow
) -> list[ReferenceTable]:
    """Tables the source column may reference: every model table except its own."""
    grouped: dict[str, list[DetailRow]] = {}
    refs: dict[str, TableRef] = {}
    for row in sorted(details, key=lambda detail: detail.column_order or 0):
        if _same_table(row.ref, source.ref):
            continue
        path = row.ref.full_path.lower()
        refs.setdefault(path, row.ref)
        grouped.setdefault(path, []).append(row)

    options = []
    for path in sorted(grouped):
        relationships: dict[str, list[Link]] = {}
        for link in links:
            if _same_table(link.source.ref, source.ref) and _same_table(link.target.ref, refs[path]):
                relationships.setdefault(link.relationship_id, []).append(link)
        options.append(
            ReferenceTable(
                refs[path],
                tuple(grouped[path]),
                tuple(
                    (relationship_id, tuple(sorted(pairs, key=lambda link: link.pair_order)))
                    for relationship_id, pairs in relationships.items()
                ),
            )
        )
    return options


def resolve_reference(
    details: Sequence[DetailRow], table: str | None, column: str | None
) -> DetailRow:
    """The active column a typed reference names. Raises LinkError."""
    if not table:
        raise LinkError("reference_table is required when is_fk is true")
    if not column:
        raise LinkError("reference_column is required when is_fk is true")
    target_ref, error = resolve_reference_table(table, {row.ref for row in details})
    if error:
        raise LinkError(error)
    for row in details:
        if row.ref == target_ref and row.column_name.lower() == column.strip().lower():
            return row
    raise LinkError(f"reference_column '{column}' is not a column of {target_ref.full_path}")


def import_references(
    catalog: Catalog, data_model_id: str, references: Sequence[Reference]
) -> ImportLinks:
    """Turn template references into one-pair relationships."""
    result = ImportLinks()
    for reference in references:
        details = list_details(catalog, data_model_id)
        source_pk = reference.source.key(data_model_id)
        try:
            target = resolve_reference(details, reference.table, reference.column)
            already = any(
                link.source.attribute_pk == source_pk and link.target.attribute_pk == target.attribute_pk
                for link in list_links(catalog, data_model_id, details)
            )
            if already:
                result.unchanged += 1
                continue
            add_link(catalog, data_model_id, source_pk, target.attribute_pk)
        except LinkError as error:
            result.rejected.append((reference.row_number, str(error)))
            continue
        result.added += 1
    return result
