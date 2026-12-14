"""Model headers in `data_model_name`, with history."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from data_profiler.catalog.connection import Catalog
from data_profiler.dialects import PROVIDERS

GMT_MINUS_6 = timezone(timedelta(hours=-6))


class ModelError(ValueError):
    pass


@dataclass(frozen=True)
class DataModel:
    data_model_id: str
    model_name: str
    sql_provider: str


def now_gmt6() -> datetime:
    return datetime.now(GMT_MINUS_6).replace(tzinfo=None)


def _check(name: str, provider: str) -> tuple[str, str]:
    clean_name = (name or "").strip()
    clean_provider = (provider or "").strip().lower()
    if not clean_name:
        raise ModelError("Model name is required.")
    if clean_provider not in PROVIDERS:
        raise ModelError(f"sql_provider must be one of: {', '.join(PROVIDERS)}.")
    return clean_name, clean_provider


def list_models(catalog: Catalog) -> list[DataModel]:
    rows = catalog.connection.execute(
        f"""
        SELECT data_model_id, model_name, sql_provider
        FROM {catalog.table("data_model_name")}
        WHERE is_active
        ORDER BY lower(model_name)
        """
    ).fetchall()
    return [DataModel(*row) for row in rows]


def get_model(catalog: Catalog, data_model_id: str) -> DataModel | None:
    row = catalog.connection.execute(
        f"""
        SELECT data_model_id, model_name, sql_provider
        FROM {catalog.table("data_model_name")}
        WHERE is_active AND data_model_id = ?
        """,
        [data_model_id],
    ).fetchone()
    return DataModel(*row) if row else None


def _name_taken(catalog: Catalog, name: str, except_id: str | None = None) -> bool:
    row = catalog.connection.execute(
        f"""
        SELECT COUNT(*) FROM {catalog.table("data_model_name")}
        WHERE is_active AND lower(model_name) = lower(?)
          AND data_model_id IS DISTINCT FROM ?
        """,
        [name, except_id],
    ).fetchone()
    return bool(row and row[0])


def create_model(catalog: Catalog, name: str, provider: str) -> DataModel:
    clean_name, clean_provider = _check(name, provider)
    if _name_taken(catalog, clean_name):
        raise ModelError(f"The name '{clean_name}' is taken by an active model.")
    model = DataModel(str(uuid.uuid4()), clean_name, clean_provider)
    catalog.connection.execute(
        f"INSERT INTO {catalog.table('data_model_name')} VALUES (?, ?, ?, TRUE, ?)",
        [model.data_model_id, model.model_name, model.sql_provider, now_gmt6()],
    )
    return model


def update_model(catalog: Catalog, data_model_id: str, name: str, provider: str) -> DataModel:
    """Deactivate the current header and insert the new one with the same id."""
    clean_name, clean_provider = _check(name, provider)
    current = get_model(catalog, data_model_id)
    if current is None:
        raise ModelError("Model not found.")
    if current.model_name == clean_name and current.sql_provider == clean_provider:
        return current
    if _name_taken(catalog, clean_name, except_id=data_model_id):
        raise ModelError(f"The name '{clean_name}' is taken by an active model.")
    updated = DataModel(data_model_id, clean_name, clean_provider)
    stamp = now_gmt6()
    connection = catalog.connection
    connection.execute("BEGIN TRANSACTION")
    try:
        connection.execute(
            f"""
            UPDATE {catalog.table("data_model_name")}
            SET is_active = FALSE, load_date = ?
            WHERE data_model_id = ? AND is_active
            """,
            [stamp, data_model_id],
        )
        connection.execute(
            f"INSERT INTO {catalog.table('data_model_name')} VALUES (?, ?, ?, TRUE, ?)",
            [updated.data_model_id, updated.model_name, updated.sql_provider, stamp],
        )
        connection.execute("COMMIT")
    except Exception:
        connection.execute("ROLLBACK")
        raise
    return updated
