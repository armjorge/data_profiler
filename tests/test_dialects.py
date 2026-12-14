import pytest

from data_profiler.dialects import (
    UnsupportedProviderError,
    get_dialect,
    supported_providers,
)
from data_profiler.dialects.duckdb import quoting as duckdb_quoting
from data_profiler.dialects.snowflake import quoting as snowflake_quoting


def test_supported_providers_are_snowflake_and_duckdb():
    assert supported_providers() == ("snowflake", "duckdb")


@pytest.mark.parametrize("provider", ["snowflake", "duckdb", "Snowflake", " DUCKDB "])
def test_get_dialect_returns_supported(provider):
    assert get_dialect(provider).name == provider.strip().lower()


@pytest.mark.parametrize("provider,label", [("postgresql", "PostgreSQL"), ("redshift", "Redshift")])
def test_get_dialect_refuses_unsupported(provider, label):
    with pytest.raises(UnsupportedProviderError) as error:
        get_dialect(provider)
    message = str(error.value)
    assert label in message
    assert "Snowflake and DuckDB" in message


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


def test_duckdb_quoted_reserved_word_parses():
    import duckdb

    connection = duckdb.connect()
    connection.execute('CREATE TABLE "my table" ("order" INTEGER, "Order Id" INTEGER)')
    connection.execute("INSERT INTO \"my table\" VALUES (1, 2)")
    column = duckdb_quoting.quote_identifier("order")
    table = duckdb_quoting.quote_identifier("my table")
    assert connection.execute(f"SELECT {column} FROM {table}").fetchall() == [(1,)]
