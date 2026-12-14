"""Bring a catalog created before relationships up to date.

Runs on every connect. Filling `attribute_pk` and settling case duplicates only
touch rows that need it. Old foreign keys are copied only on the connect that
creates `data_model_relations`, so they are never copied twice.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from data_profiler.catalog.details import DetailRow, attribute_key, list_details
from data_profiler.catalog.models import now_gmt6

if TYPE_CHECKING:
    from data_profiler.catalog.connection import Catalog


def _fill_attribute_keys(catalog: Catalog) -> None:
    table = catalog.table("data_model_details")
    missing = catalog.connection.execute(
        f"""
        SELECT DISTINCT data_model_id, database_name, schema_name, table_name, column_name
        FROM {table} WHERE attribute_pk IS NULL
        """
    ).fetchall()
    for model_id, database, schema, name, column in missing:
        catalog.connection.execute(
            f"""
            UPDATE {table} SET attribute_pk = ?
            WHERE attribute_pk IS NULL AND data_model_id = ?
              AND database_name IS NOT DISTINCT FROM ?
              AND schema_name IS NOT DISTINCT FROM ?
              AND table_name = ? AND column_name = ?
            """,
            [attribute_key(model_id, database, schema, name, column), model_id, database, schema, name, column],
        )


def _settle_case_duplicates(catalog: Catalog) -> None:
    """Keep the newest active row when several differ only in case."""
    table = catalog.table("data_model_details")
    stale = catalog.connection.execute(
        f"""
        SELECT data_model_id, database_name, schema_name, table_name, column_name, load_date
        FROM (
            SELECT *, ROW_NUMBER() OVER (
                PARTITION BY data_model_id, attribute_pk ORDER BY load_date DESC, column_order DESC
            ) AS position
            FROM {table} WHERE is_active
        ) WHERE position > 1
        """
    ).fetchall()
    stamp = now_gmt6()
    for model_id, database, schema, name, column, load_date in stale:
        catalog.connection.execute(
            f"""
            UPDATE {table} SET is_active = FALSE, load_date = ?
            WHERE is_active AND data_model_id = ?
              AND database_name IS NOT DISTINCT FROM ?
              AND schema_name IS NOT DISTINCT FROM ?
              AND table_name = ? AND column_name = ? AND load_date = ?
            """,
            [stamp, model_id, database, schema, name, column, load_date],
        )


def _copy_legacy_foreign_keys(catalog: Catalog) -> None:
    from data_profiler.catalog.relations import LinkError, insert_link, resolve_reference

    legacy = catalog.connection.execute(
        f"""
        SELECT data_model_id, database_name, schema_name, table_name, column_name,
               reference_table, reference_column
        FROM {catalog.table("data_model_details")}
        WHERE is_active AND is_fk
        """
    ).fetchall()
    details_by_model: dict[str, list[DetailRow]] = {}
    copied: set[tuple[str, str, str]] = set()
    for model_id, database, schema, name, column, reference_table, reference_column in legacy:
        if model_id not in details_by_model:
            details_by_model[model_id] = list_details(catalog, model_id)
        source = DetailRow(name, column, database, schema)
        try:
            target = resolve_reference(details_by_model[model_id], reference_table, reference_column)
        except LinkError:
            continue
        if source.ref.full_path.lower() == target.ref.full_path.lower():
            continue
        source_pk = source.key(model_id)
        if (model_id, source_pk, target.attribute_pk) in copied:
            continue
        copied.add((model_id, source_pk, target.attribute_pk))
        insert_link(catalog, model_id, str(uuid.uuid4()), 1, source_pk, target.attribute_pk)


def upgrade_catalog(catalog: Catalog, copy_legacy_foreign_keys: bool) -> None:
    _fill_attribute_keys(catalog)
    _settle_case_duplicates(catalog)
    if copy_legacy_foreign_keys:
        _copy_legacy_foreign_keys(catalog)
