"""Where the model catalog lives: a local DuckDB file or a MotherDuck database."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Mapping

import duckdb

CATALOG_SCHEMA = "schema_modeling"
LOCAL_CATALOG = "db_modeling"
DEFAULT_LOCAL_PATH = "./db_modeling.duckdb"
DEFAULT_MOTHERDUCK_DATABASE = "db_modeling"
URL_VARIABLE = "duckdburl"
TOKEN_VARIABLES = ("motherduck_token", "MOTHERDUCK_TOKEN")


class CatalogConnectionError(RuntimeError):
    pass


@dataclass(frozen=True)
class CatalogTarget:
    kind: Literal["local", "motherduck"]
    location: str

    @property
    def url(self) -> str:
        return self.location if self.kind == "local" else f"md:{self.location}"

    @property
    def database(self) -> str:
        """The catalog name that prefixes `schema_modeling`."""
        return LOCAL_CATALOG if self.kind == "local" else self.location


def target_from_url(url: str) -> CatalogTarget:
    text = url.strip()
    if text.lower().startswith("md:"):
        database = text[3:].split("?")[0].strip() or DEFAULT_MOTHERDUCK_DATABASE
        return CatalogTarget("motherduck", database)
    if not text:
        raise CatalogConnectionError("duckdburl is empty")
    return CatalogTarget("local", text)


def configured_target(env: Mapping[str, str] | None = None) -> CatalogTarget | None:
    values = os.environ if env is None else env
    url = (values.get(URL_VARIABLE) or "").strip()
    return target_from_url(url) if url else None


def motherduck_token(env: Mapping[str, str] | None = None) -> str | None:
    values = os.environ if env is None else env
    for name in TOKEN_VARIABLES:
        token = (values.get(name) or "").strip()
        if token:
            return token
    return None


def persist_hint(target: CatalogTarget) -> str:
    lines = [f"{URL_VARIABLE}={target.url}"]
    if target.kind == "motherduck":
        lines.append("motherduck_token=<your MotherDuck token>")
    return "\n".join(lines)


@dataclass
class Catalog:
    target: CatalogTarget
    connection: duckdb.DuckDBPyConnection

    def table(self, name: str) -> str:
        return f'"{self.target.database}"."{CATALOG_SCHEMA}"."{name}"'

    def close(self) -> None:
        self.connection.close()


_local_instance: duckdb.DuckDBPyConnection | None = None


def _local_connection(path: Path) -> duckdb.DuckDBPyConnection:
    """One process-wide instance, because DuckDB lets a file be attached only once."""
    global _local_instance
    if _local_instance is None:
        _local_instance = duckdb.connect()
    row = _local_instance.execute(
        "SELECT path FROM duckdb_databases() WHERE database_name = ?", [LOCAL_CATALOG]
    ).fetchone()
    wanted = path.resolve()
    if row and Path(row[0]).resolve() != wanted:
        _local_instance.execute(f"DETACH {LOCAL_CATALOG}")
        row = None
    if not row:
        escaped = str(wanted).replace("'", "''")
        _local_instance.execute(f"ATTACH '{escaped}' AS {LOCAL_CATALOG}")
    return _local_instance.cursor()


def connect(target: CatalogTarget, token: str | None = None) -> Catalog:
    try:
        if target.kind == "local":
            path = Path(target.location).expanduser()
            if not path.parent.exists():
                raise CatalogConnectionError(f"folder {path.parent} does not exist")
            connection = _local_connection(path)
        else:
            if not token:
                raise CatalogConnectionError(
                    "A MotherDuck token is required. Set motherduck_token in .env or the terminal."
                )
            connection = duckdb.connect("md:", config={"motherduck_token": token})
            name = target.location.replace('"', '""')
            connection.execute(f'CREATE DATABASE IF NOT EXISTS "{name}"')
    except CatalogConnectionError:
        raise
    except duckdb.Error as error:
        message = str(error)
        if token:
            message = message.replace(token, "***")
        raise CatalogConnectionError(message) from error

    catalog = Catalog(target, connection)
    ensure_schema(catalog)
    return catalog


def _table_exists(catalog: Catalog, name: str) -> bool:
    return bool(
        catalog.connection.execute(
            """
            SELECT COUNT(*) FROM information_schema.tables
            WHERE table_catalog = ? AND table_schema = ? AND table_name = ?
            """,
            [catalog.target.database, CATALOG_SCHEMA, name],
        ).fetchone()[0]
    )


def _column_nullable(catalog: Catalog, table: str, column: str) -> bool:
    row = catalog.connection.execute(
        """
        SELECT is_nullable FROM information_schema.columns
        WHERE table_catalog = ? AND table_schema = ? AND table_name = ? AND column_name = ?
        """,
        [catalog.target.database, CATALOG_SCHEMA, table, column],
    ).fetchone()
    return row is not None and row[0] == "YES"


def ensure_schema(catalog: Catalog) -> None:
    from data_profiler.catalog.upgrade import upgrade_catalog

    connection = catalog.connection
    connection.execute(
        f'CREATE SCHEMA IF NOT EXISTS "{catalog.target.database}"."{CATALOG_SCHEMA}"'
    )
    relations_existed = _table_exists(catalog, "data_model_relations")
    connection.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {catalog.table("data_model_name")} (
            data_model_id VARCHAR NOT NULL,
            model_name VARCHAR NOT NULL,
            sql_provider VARCHAR NOT NULL,
            is_active BOOLEAN NOT NULL,
            load_date TIMESTAMP NOT NULL
        )
        """
    )
    connection.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {catalog.table("data_model_details")} (
            data_model_id VARCHAR NOT NULL,
            database_name VARCHAR,
            schema_name VARCHAR,
            table_name VARCHAR NOT NULL,
            column_name VARCHAR NOT NULL,
            column_description VARCHAR,
            column_type VARCHAR,
            is_pk BOOLEAN NOT NULL,
            is_fk BOOLEAN,
            reference_table VARCHAR,
            reference_column VARCHAR,
            column_order INTEGER NOT NULL,
            is_active BOOLEAN NOT NULL,
            load_date TIMESTAMP NOT NULL,
            attribute_pk VARCHAR
        )
        """
    )
    details = catalog.table("data_model_details")
    connection.execute(f"ALTER TABLE {details} ADD COLUMN IF NOT EXISTS attribute_pk VARCHAR")
    if not _column_nullable(catalog, "data_model_details", "is_fk"):
        connection.execute(f"ALTER TABLE {details} ALTER COLUMN is_fk DROP NOT NULL")
    connection.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {catalog.table("data_model_relations")} (
            data_model_id VARCHAR NOT NULL,
            relationship_id VARCHAR NOT NULL,
            pair_order INTEGER NOT NULL,
            from_attribute_pk VARCHAR NOT NULL,
            to_attribute_pk VARCHAR NOT NULL,
            is_active BOOLEAN NOT NULL,
            load_date TIMESTAMP NOT NULL
        )
        """
    )
    connection.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {catalog.table("odbc_connection")} (
            connection_id VARCHAR NOT NULL,
            label VARCHAR NOT NULL,
            sql_provider VARCHAR NOT NULL,
            dsn_or_conn VARCHAR NOT NULL,
            is_active BOOLEAN NOT NULL,
            load_date TIMESTAMP NOT NULL
        )
        """
    )
    upgrade_catalog(catalog, copy_legacy_foreign_keys=not relations_existed)
