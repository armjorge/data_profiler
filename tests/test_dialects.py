import pytest

from data_profiler.dialects import (
    UnsupportedProviderError,
    get_dialect,
    supported_providers,
)
from data_profiler.dialects.duckdb import quoting as duckdb_quoting
from data_profiler.dialects.redshift import quoting as redshift_quoting
from data_profiler.dialects.snowflake import quoting as snowflake_quoting
from data_profiler.tables import TableRef, TableSpec


def test_supported_providers_include_redshift():
    assert supported_providers() == ("snowflake", "duckdb", "redshift")


@pytest.mark.parametrize(
    "provider", ["snowflake", "duckdb", "redshift", "Snowflake", " DUCKDB ", "Redshift"]
)
def test_get_dialect_returns_supported(provider):
    assert get_dialect(provider).name == provider.strip().lower()


def test_get_dialect_refuses_postgresql():
    with pytest.raises(UnsupportedProviderError) as error:
        get_dialect("postgresql")
    message = str(error.value)
    assert "PostgreSQL" in message
    assert "Redshift" in message


@pytest.mark.parametrize(
    "name,expected",
    [
        ("orders", "orders"),
        ("ORDERS", "ORDERS"),
        ("order", '"order"'),
        ("Order Id", '"Order Id"'),
        ("OrderId", '"OrderId"'),
        ('we"ird', '"we""ird"'),
    ],
)
def test_snowflake_quoting(name, expected):
    assert snowflake_quoting.quote_identifier(name) == expected


@pytest.mark.parametrize(
    "name,expected",
    [
        ("orders", '"orders"'),
        ("order", '"order"'),
        ("Order Id", '"Order Id"'),
        ('we"ird', '"we""ird"'),
    ],
)
def test_duckdb_quoting(name, expected):
    assert duckdb_quoting.quote_identifier(name) == expected


@pytest.mark.parametrize(
    "name,expected",
    [
        ("orders", '"orders"'),
        ("order", '"order"'),
        ("Order Id", '"Order Id"'),
        ('we"ird', '"we""ird"'),
    ],
)
def test_redshift_quoting(name, expected):
    assert redshift_quoting.quote_identifier(name) == expected


def test_duckdb_quoted_reserved_word_parses():
    import duckdb

    connection = duckdb.connect()
    connection.execute('CREATE TABLE "my table" ("order" INTEGER, "Order Id" INTEGER)')
    connection.execute('INSERT INTO "my table" VALUES (1, 2)')
    column = duckdb_quoting.quote_identifier("order")
    table = duckdb_quoting.quote_identifier("my table")
    assert connection.execute(f"SELECT {column} FROM {table}").fetchall() == [(1,)]


def test_redshift_sql_smoke():
    dialect = get_dialect("redshift")
    ref = TableRef("db", "sch", "orders")
    spec = TableSpec(ref, keys=("id",), columns=("id", "name"))
    checks = dialect.simple_checks(ref, ["id"])
    assert '"db"."sch"."orders"' in checks
    profile = dialect.data_profile([spec], "safe")
    assert "total_rows" in profile.lower() or "Total rows" in profile or "metric_name" in profile
    assert dialect.variations([spec])
