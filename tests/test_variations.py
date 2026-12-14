from data_profiler.dialects import get_dialect
from data_profiler.tables import TableRef, TableSpec

ORDERS = TableSpec(
    TableRef(None, "sales", "orders"),
    keys=("pk1", "pk2"),
    columns=("pk1", "pk2", "att1", "att2"),
)


def test_duckdb_variations_on_sample(sample_db):
    sample_db.execute(
        """
        CREATE TABLE sales.items AS
        SELECT * FROM (VALUES (1, 'same', 'a'), (1, 'same', NULL), (2, 'same', 'b')) AS v(id, constant, varying)
        """
    )
    items = TableSpec(TableRef(None, "sales", "items"), keys=("id",), columns=("id", "constant", "varying"))
    sql = get_dialect("duckdb").variations([ORDERS, items])
    cursor = sample_db.execute(sql)
    assert [column[0] for column in cursor.description] == ["table_name", "column_name", "is_variable"]
    rows = {(row[0], row[1]): row[2] for row in cursor.fetchall()}
    assert rows == {
        ("sales.orders", "att1"): False,
        ("sales.orders", "att2"): True,
        ("sales.items", "constant"): True,
        ("sales.items", "varying"): False,
    }


def test_null_counts_as_its_own_value(sample_db):
    sample_db.execute("CREATE TABLE sales.n AS SELECT * FROM (VALUES (1, NULL), (1, 'A')) AS v(id, att)")
    spec = TableSpec(TableRef(None, "sales", "n"), keys=("id",), columns=("id", "att"))
    rows = sample_db.execute(get_dialect("duckdb").variations([spec])).fetchall()
    assert rows == [("sales.n", "att", False)]


def test_snowflake_variations_text():
    sql = get_dialect("snowflake").variations([ORDERS])
    assert "orders_group_variations AS" in sql
    assert "orders_filter_variations AS" in sql
    assert "orders_pivoted_variations AS" in sql
    assert "BOOLAND_AGG(\"att1\") AS \"att1\"" in sql
    assert "COUNT(DISTINCT COALESCE(CAST(att1 AS VARCHAR), 'null')) = 1" in sql
    assert "GROUP BY pk1, pk2" in sql
    assert "'sales.orders' AS \"table_name\"" in sql
