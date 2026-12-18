from pathlib import Path

import pytest

from data_profiler.catalog.connection import connect, target_from_url
from data_profiler.catalog.odbc_connections import (
    OdbcConnectionError,
    add_connection,
    deactivate_connection,
    get_connection,
    list_connections,
    mask_dsn_or_conn,
    update_connection,
)
from data_profiler.execution.odbc_discover import _parse_ini_sections, list_odbc_dsns


@pytest.fixture
def catalog(tmp_path):
    catalog = connect(target_from_url(str(tmp_path / "db_modeling.duckdb")))
    yield catalog
    catalog.close()


def test_odbc_connection_crud_round_trip(catalog):
    assert list_connections(catalog) == []
    created = add_connection(catalog, "prod", "snowflake", "SnowflakeProd")
    assert created.label == "prod"
    assert created.sql_provider == "snowflake"
    assert created.dsn_or_conn == "SnowflakeProd"
    listed = list_connections(catalog, "snowflake")
    assert [row.connection_id for row in listed] == [created.connection_id]
    assert list_connections(catalog, "duckdb") == []

    updated = update_connection(
        catalog, created.connection_id, "prod-east", "snowflake", "DSN=Other;PWD=secret"
    )
    assert updated.label == "prod-east"
    assert get_connection(catalog, created.connection_id).dsn_or_conn == "DSN=Other;PWD=secret"
    assert mask_dsn_or_conn(updated.dsn_or_conn) == "DSN=Other;PWD=***"

    deactivate_connection(catalog, created.connection_id)
    assert list_connections(catalog) == []
    assert get_connection(catalog, created.connection_id) is None


def test_odbc_connection_validation(catalog):
    with pytest.raises(OdbcConnectionError, match="label"):
        add_connection(catalog, "  ", "snowflake", "X")
    with pytest.raises(OdbcConnectionError, match="sql_provider"):
        add_connection(catalog, "x", "oracle", "X")
    with pytest.raises(OdbcConnectionError, match="DSN"):
        add_connection(catalog, "x", "snowflake", " ")


def test_parse_ini_sections(tmp_path):
    path = tmp_path / "odbcinst.ini"
    path.write_text("[ODBC]\n[Snowflake ODBC]\nDriver=lib.so\n[DuckDB Driver]\n")
    assert _parse_ini_sections(path) == ["Snowflake ODBC", "DuckDB Driver"]


def test_list_odbc_dsns_from_fixture(tmp_path, monkeypatch):
    ini = tmp_path / "odbc.ini"
    ini.write_text("[MotherDuck]\nDriver=DuckDB Driver\n[Snowflake]\nDriver=Snowflake\n")
    monkeypatch.setenv("ODBCINI", str(ini))
    monkeypatch.setattr("data_profiler.execution.odbc_discover.platform.system", lambda: "Darwin")
    names = list_odbc_dsns()
    assert "MotherDuck" in names and "Snowflake" in names
