import csv

import duckdb
import pytest

from data_profiler.catalog.details import DetailRow
from data_profiler.catalog.relations import Link
from data_profiler.dialects import UnsupportedProviderError
from data_profiler.dialects.duckdb.relationships import relationship_sql as duckdb_sql
from data_profiler.dialects.snowflake.relationships import relationship_sql as snowflake_sql
from data_profiler.relationships import (
    Relationship,
    model_relationships,
    relationship_file_name,
    relationship_result_folder,
    relationship_result_path,
    relationship_sql_files,
    write_relationship_sql,
)
from data_profiler.relationships.analysis import (
    RelationshipAnalysisError,
    create_report,
    load_report,
    read_raw,
    report_path,
    summarize,
)
from data_profiler.tables import TableRef

FACT = TableRef(None, "sales", "fact_table")
DIMENSION = TableRef(None, "sales", "dimension_table")
PAINS = Relationship("r1", FACT, ("fk1", "fk2"), DIMENSION, ("pk1", "pk2"))

PAINS_RAW = [
    ("1-01", "match", 1, 1, "one to one"),
    ("1-02", "match", 40, 1, "one to many"),
    ("1-03", "match", 1, 3, "many to one"),
    ("1-04", "match", 40, 3, "many to many"),
    ("1-05", "missing dimension", 2, 0, None),
    ("1-06", "unused dimension", 0, 1, None),
    ("null_t1-07", "missing dimension", 1, 0, None),
    ("null_t2-07", "unused dimension", 0, 1, None),
]

PAINS_SUMMARY = [
    ("match", "one to one", 1, 1, 1),
    ("match", "one to many", 1, 1, 3),
    ("match", "many to one", 1, 40, 1),
    ("match", "many to many", 1, 40, 3),
    ("missing dimension", "", 2, 3, 0),
    ("unused dimension", "", 2, 0, 2),
]


@pytest.fixture
def warehouse():
    connection = duckdb.connect()
    connection.execute("CREATE SCHEMA sales")
    connection.execute("CREATE TABLE sales.fact_table (fk1 INTEGER, fk2 VARCHAR)")
    connection.execute("CREATE TABLE sales.dimension_table (pk1 INTEGER, pk2 VARCHAR)")
    fact = {(1, "01"): 1, (1, "02"): 40, (1, "03"): 1, (1, "04"): 40, (1, "05"): 2, (None, "07"): 1}
    dimension = {(1, "01"): 1, (1, "02"): 1, (1, "03"): 3, (1, "04"): 3, (1, "06"): 1, (None, "07"): 1}
    for table, counts in (("fact_table", fact), ("dimension_table", dimension)):
        for key, count in counts.items():
            connection.executemany(f"INSERT INTO sales.{table} VALUES (?, ?)", [key] * count)
    yield connection
    connection.close()


def _run(connection, sql):
    return sorted(connection.execute(sql).fetchall())


def _write_raw(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["joined_keys", "result", "t1_rows", "t2_rows", "kind_of_join"])
        writer.writerows(rows)


def test_duckdb_sql_classifies_every_key(warehouse):
    sql = duckdb_sql(FACT, PAINS.fact_columns, DIMENSION, PAINS.dimension_columns, PAINS.label)
    assert sql.startswith("-- relationship: sales.fact_table(fk1, fk2) -> sales.dimension_table(pk1, pk2)\n")
    assert _run(warehouse, sql) == sorted(PAINS_RAW)
    columns = [column[0] for column in warehouse.execute(sql).description]
    assert columns == ["joined_keys", "result", "t1_rows", "t2_rows", "kind_of_join"]


def test_duckdb_sql_one_column_key(warehouse):
    sql = duckdb_sql(FACT, ["fk2"], DIMENSION, ["pk2"], "one column")
    rows = {row[0]: row for row in _run(warehouse, sql)}
    assert rows["07"] == ("07", "match", 1, 1, "one to one")
    assert rows["05"] == ("05", "missing dimension", 2, 0, None)


def test_mismatched_columns_are_refused():
    with pytest.raises(ValueError):
        duckdb_sql(FACT, ["fk1", "fk2"], DIMENSION, ["pk1"], "bad")


def test_snowflake_sql_quoting():
    sql = snowflake_sql(
        TableRef("DB", "SALES", "Order Items"),
        ["order_id", "Select"],
        TableRef("DB", "SALES", "ORDERS"),
        ["ID", "group"],
        "label",
    )
    assert 'FROM DB.SALES."Order Items"' in sql
    assert "FROM DB.SALES.ORDERS" in sql
    assert "COALESCE(CAST(order_id AS VARCHAR), 'null_t1') AS k1" in sql
    assert "COALESCE(CAST(\"Select\" AS VARCHAR), 'null_t1') AS k2" in sql
    assert "COALESCE(CAST(\"group\" AS VARCHAR), 'null_t2') AS k2" in sql
    for alias in ("joined_keys", "result", "t1_rows", "t2_rows", "kind_of_join"):
        assert f'AS "{alias}"' in sql


def _row(table, column):
    return DetailRow(table_name=table, schema_name="sales", column_name=column)


def test_model_relationships_groups_pairs_in_order():
    links = [
        Link("r2", 1, _row("orders", "customer_id"), _row("customers", "customer_id")),
        Link("r1", 2, _row("items", "order_pk2"), _row("orders", "pk2")),
        Link("r1", 1, _row("items", "order_pk1"), _row("orders", "pk1")),
    ]
    first, second = model_relationships(links)
    assert first.label == "sales.items(order_pk1, order_pk2) -> sales.orders(pk1, pk2)"
    assert first.relationship_id == "r1"
    assert second.label == "sales.orders(customer_id) -> sales.customers(customer_id)"


def test_file_name_is_stable():
    name = relationship_file_name("duckdb", PAINS)
    same = Relationship("other id", FACT, ("FK1", "fk2"), DIMENSION, ("pk1", "pk2"))
    assert name == relationship_file_name("duckdb", same)
    assert name.startswith("duckdb_relationship_") and len(name) == len("duckdb_relationship_") + 12 + 4
    assert name != relationship_file_name("snowflake", PAINS)


def test_write_removes_stale_files_of_the_provider(tmp_path):
    other = Relationship("r2", FACT, ("fk1",), DIMENSION, ("pk1",))
    first = write_relationship_sql("sales", "duckdb", [PAINS, other], root=tmp_path)
    assert len(first.files) == 2
    snowflake = write_relationship_sql("sales", "Snowflake", [PAINS], root=tmp_path)
    second = write_relationship_sql("sales", "duckdb", [PAINS], root=tmp_path)
    assert [path.name for path in second.removed] == [relationship_file_name("duckdb", other)]
    assert snowflake.files[0].exists()
    assert [path.name for path in relationship_sql_files("sales", root=tmp_path)] == sorted(
        [relationship_file_name("duckdb", PAINS), relationship_file_name("snowflake", PAINS)]
    )


def test_write_nothing_without_relationships(tmp_path):
    result = write_relationship_sql("sales", "duckdb", [], root=tmp_path)
    assert result.files == [] and not result.folder.exists()


def test_unsupported_provider_writes_nothing(tmp_path):
    with pytest.raises(UnsupportedProviderError):
        write_relationship_sql("sales", "postgresql", [PAINS], root=tmp_path)
    assert not (tmp_path / "sales").exists()


def test_sql_files_lists_only_relationship_files(tmp_path):
    write_relationship_sql("sales", "duckdb", [PAINS], root=tmp_path)
    folder = tmp_path / "sales" / "relationships_sql"
    (folder / "notes.sql").write_text("")
    (folder / "duckdb_safe_abc123.sql").write_text("")
    assert [path.name for path in relationship_sql_files("sales", root=tmp_path)] == [
        relationship_file_name("duckdb", PAINS)
    ]


def test_summary_matches_pains(tmp_path):
    path = tmp_path / "raw.csv"
    _write_raw(path, PAINS_RAW)
    summary = summarize(read_raw(path))
    rows = [tuple(row) for row in summary[["result", "kind_of_join", "keys", "t1_rows", "t2_rows"]].itertuples(index=False)]
    assert rows == PAINS_SUMMARY
    assert list(summary["pct_keys"]) == ["12.5%", "12.5%", "12.5%", "12.5%", "25%", "25%"]
    assert list(summary["pct_t1_rows"]) == ["1.18%", "1.18%", "47.06%", "47.06%", "3.53%", "0%"]


def test_raw_reads_kind_from_left_to_right(tmp_path):
    path = tmp_path / "raw.csv"
    _write_raw(path, [("7", "match", 1, 150, "many to one"), ("8", "match", 40, 1, "one to many")])
    before = path.read_text()
    raw = read_raw(path)
    assert list(raw["kind_of_join"]) == ["one to many", "many to one"]
    assert path.read_text() == before


def test_one_campaign_row_to_many_leads(tmp_path):
    path = tmp_path / "raw.csv"
    leads = [150] * 322 + [48467 - 150 * 322]
    _write_raw(path, [(str(key), "match", 1, count, "many to one") for key, count in enumerate(leads)])
    summary = summarize(read_raw(path))
    assert summary.iloc[0][["result", "kind_of_join", "keys", "t1_rows", "t2_rows"]].tolist() == [
        "match", "one to many", 323, 323, 48467
    ]


def test_summary_without_fact_rows(tmp_path):
    path = tmp_path / "raw.csv"
    _write_raw(path, [("9", "unused dimension", 0, 2, None)])
    summary = summarize(read_raw(path))
    assert list(summary["pct_t1_rows"]) == ["0%"] and list(summary["pct_keys"]) == ["100%"]
    _write_raw(path, [])
    assert summarize(read_raw(path)).empty


def test_report_lists_missing_relationships(tmp_path, warehouse):
    other = Relationship("r2", FACT, ("fk2",), DIMENSION, ("pk2",))
    with pytest.raises(RelationshipAnalysisError):
        create_report("sales", "duckdb", [PAINS, other], root=tmp_path)
    _write_raw(relationship_result_path("sales", "duckdb", PAINS, root=tmp_path), PAINS_RAW)
    assert relationship_result_path("sales", "duckdb", PAINS, root=tmp_path).parent == relationship_result_folder(
        "sales", root=tmp_path
    )
    report = create_report("sales", "duckdb", [PAINS, other], root=tmp_path)
    assert report.missing == [other.label]
    assert set(report.frame["relationship"]) == {PAINS.label}
    assert report_path("sales", root=tmp_path).exists()
    saved = load_report("sales", root=tmp_path)
    assert list(saved.columns) == [
        "relationship", "result", "kind_of_join", "keys", "t1_rows", "t2_rows", "pct_keys", "pct_t1_rows"
    ]
    assert saved["t1_rows"].sum() == 85
