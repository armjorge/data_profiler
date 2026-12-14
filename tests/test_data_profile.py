import pytest

from data_profiler.dialects import get_dialect
from data_profiler.dialects.base import PROFILE_COLUMNS
from data_profiler.tables import TableRef, TableSpec

ORDERS = TableSpec(
    TableRef(None, "sales", "orders"),
    keys=("pk1", "pk2"),
    columns=("pk1", "pk2", "att1", "att2"),
)
LOGS = TableSpec(TableRef(None, "sales", "logs"), keys=(), columns=("message", "level"))


def _metrics(connection, sql):
    cursor = connection.execute(sql)
    assert tuple(column[0] for column in cursor.description) == PROFILE_COLUMNS
    return {
        (row[2], row[4], row[5]): row[6]
        for row in cursor.fetchall()
    }


EXPECTED = {
    ("orders", "total_rows", None): 7,
    ("orders", "unique_rows", None): 5,
    ("orders", "pk_uniqueness", None): 4,
    ("orders", "nulls_pk", "pk1"): 1,
    ("orders", "nulls_pk", "pk2"): 1,
    ("logs", "total_rows", None): 3,
    ("logs", "unique_rows", None): 2,
}


@pytest.mark.parametrize("mode", ["safe", "not_safe"])
def test_duckdb_modes_return_expected_metrics(sample_db, mode):
    sql = get_dialect("duckdb").data_profile([ORDERS, LOGS], mode)
    assert _metrics(sample_db, sql) == EXPECTED


def test_duckdb_mode_column_matches(sample_db):
    sql = get_dialect("duckdb").data_profile([ORDERS], "safe")
    modes = {row[3] for row in sample_db.execute(sql).fetchall()}
    assert modes == {"safe"}


def test_duckdb_safe_has_no_full_row_distinct():
    sql = get_dialect("duckdb").data_profile([ORDERS, LOGS], "safe")
    assert "SELECT DISTINCT *" not in sql


def test_same_table_name_in_two_schemas_gets_distinct_ctes(sample_db):
    sample_db.execute("CREATE SCHEMA other")
    sample_db.execute("CREATE TABLE other.orders AS SELECT 1 AS pk1, 'a' AS pk2")
    other = TableSpec(TableRef(None, "other", "orders"), keys=("pk1", "pk2"), columns=("pk1", "pk2"))
    sql = get_dialect("duckdb").data_profile([ORDERS, other], "not_safe")
    rows = sample_db.execute(sql).fetchall()
    totals = {row[1]: row[6] for row in rows if row[4] == "total_rows"}
    assert totals == {"sales": 7, "other": 1}


def test_snowflake_safe_uses_hash_and_no_full_row_distinct():
    sql = get_dialect("snowflake").data_profile([ORDERS, LOGS], "safe")
    assert "SELECT DISTINCT *" not in sql
    assert "COUNT(DISTINCT HASH(*)) AS unique_rows" in sql
    assert "COUNT(DISTINCT HASH(pk1, pk2)) AS pk_uniqueness" in sql
    assert "CASE WHEN pk1 IS NULL THEN HASH(*) END" in sql
    assert "FROM sales.orders" in sql


def test_snowflake_not_safe_text():
    sql = get_dialect("snowflake").data_profile([ORDERS, LOGS], "not_safe")
    assert "FROM (SELECT DISTINCT * FROM sales.orders)" in sql
    assert "FROM (SELECT DISTINCT pk1, pk2 FROM sales.orders)" in sql
    assert "COUNT(*) - COUNT(pk1) AS nulls_1" in sql
    for column in PROFILE_COLUMNS:
        assert f'AS "{column}"' in sql
    assert "'pk_uniqueness'" in sql
    logs_part = sql.split("'logs'")[1:]
    assert all("pk_uniqueness" not in part.split("UNION ALL")[0] for part in logs_part)
