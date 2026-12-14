from data_profiler.dialects import get_dialect
from data_profiler.tables import TableRef

ORDERS = TableRef(None, "sales", "orders")


def test_duckdb_simple_checks_counts(sample_db):
    sql = get_dialect("duckdb").simple_checks(ORDERS, ["pk1", "pk2"])
    rows = sample_db.execute(sql).fetchall()
    assert rows == [("Total rows", 7), ("Unique rows", 5), ("a given pks", 4)]


def test_duckdb_simple_checks_text():
    sql = get_dialect("duckdb").simple_checks(TableRef("db", "sch", "orders"), ["at1", "at2"])
    assert 'FROM "db"."sch"."orders"' in sql
    assert "SELECT DISTINCT *" in sql
    assert 'SELECT DISTINCT "at1", "at2"' in sql
    assert "'Total rows'" in sql and "'Unique rows'" in sql and "'a given pks'" in sql


def test_snowflake_simple_checks_text():
    sql = get_dialect("snowflake").simple_checks(TableRef("db", "sch", "orders"), ["at1", "order"])
    assert "FROM db.sch.orders" in sql
    assert "SELECT DISTINCT * FROM db.sch.orders" in sql
    assert 'SELECT DISTINCT at1, "order" FROM db.sch.orders' in sql
    assert 'AS "metric_name"' in sql and 'AS "metric_value"' in sql
    assert sql.index("'Total rows'") < sql.index("'Unique rows'") < sql.index("'a given pks'")
