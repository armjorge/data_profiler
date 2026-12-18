"""Named ODBC connections stored in the catalog, linked to a sql_provider."""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from data_profiler.catalog.connection import Catalog
from data_profiler.catalog.models import now_gmt6
from data_profiler.dialects import PROVIDERS


class OdbcConnectionError(ValueError):
    pass


@dataclass(frozen=True)
class OdbcConnection:
    connection_id: str
    label: str
    sql_provider: str
    dsn_or_conn: str


def _check(label: str, provider: str, dsn_or_conn: str) -> tuple[str, str, str]:
    clean_label = (label or "").strip()
    clean_provider = (provider or "").strip().lower()
    clean_dsn = (dsn_or_conn or "").strip()
    if not clean_label:
        raise OdbcConnectionError("Connection label is required.")
    if clean_provider not in PROVIDERS:
        raise OdbcConnectionError(f"sql_provider must be one of: {', '.join(PROVIDERS)}.")
    if not clean_dsn:
        raise OdbcConnectionError("DSN name or connection string is required.")
    return clean_label, clean_provider, clean_dsn


def list_connections(catalog: Catalog, provider: str | None = None) -> list[OdbcConnection]:
    sql = f"""
        SELECT connection_id, label, sql_provider, dsn_or_conn
        FROM {catalog.table("odbc_connection")}
        WHERE is_active
    """
    params: list[object] = []
    if provider:
        sql += " AND lower(sql_provider) = lower(?)"
        params.append(provider.strip())
    sql += " ORDER BY lower(label)"
    rows = catalog.connection.execute(sql, params).fetchall()
    return [OdbcConnection(*row) for row in rows]


def get_connection(catalog: Catalog, connection_id: str) -> OdbcConnection | None:
    row = catalog.connection.execute(
        f"""
        SELECT connection_id, label, sql_provider, dsn_or_conn
        FROM {catalog.table("odbc_connection")}
        WHERE is_active AND connection_id = ?
        """,
        [connection_id],
    ).fetchone()
    return OdbcConnection(*row) if row else None


def add_connection(
    catalog: Catalog, label: str, provider: str, dsn_or_conn: str
) -> OdbcConnection:
    clean_label, clean_provider, clean_dsn = _check(label, provider, dsn_or_conn)
    item = OdbcConnection(str(uuid.uuid4()), clean_label, clean_provider, clean_dsn)
    catalog.connection.execute(
        f"INSERT INTO {catalog.table('odbc_connection')} VALUES (?, ?, ?, ?, TRUE, ?)",
        [item.connection_id, item.label, item.sql_provider, item.dsn_or_conn, now_gmt6()],
    )
    return item


def update_connection(
    catalog: Catalog, connection_id: str, label: str, provider: str, dsn_or_conn: str
) -> OdbcConnection:
    current = get_connection(catalog, connection_id)
    if current is None:
        raise OdbcConnectionError("Connection not found.")
    clean_label, clean_provider, clean_dsn = _check(label, provider, dsn_or_conn)
    if (
        current.label == clean_label
        and current.sql_provider == clean_provider
        and current.dsn_or_conn == clean_dsn
    ):
        return current
    stamp = now_gmt6()
    catalog.connection.execute(
        f"UPDATE {catalog.table('odbc_connection')} SET is_active = FALSE WHERE connection_id = ? AND is_active",
        [connection_id],
    )
    updated = OdbcConnection(connection_id, clean_label, clean_provider, clean_dsn)
    catalog.connection.execute(
        f"INSERT INTO {catalog.table('odbc_connection')} VALUES (?, ?, ?, ?, TRUE, ?)",
        [updated.connection_id, updated.label, updated.sql_provider, updated.dsn_or_conn, stamp],
    )
    return updated


def deactivate_connection(catalog: Catalog, connection_id: str) -> None:
    catalog.connection.execute(
        f"UPDATE {catalog.table('odbc_connection')} SET is_active = FALSE WHERE connection_id = ? AND is_active",
        [connection_id],
    )


def mask_dsn_or_conn(value: str) -> str:
    """Hide secret-like key=value pairs for display."""
    from data_profiler.execution import mask_secrets

    return mask_secrets(value)
