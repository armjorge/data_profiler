import csv

import pytest

from data_profiler.analysis import (
    REPORT_COLUMNS,
    AnalysisError,
    TableResult,
    build_report,
    create_report,
    format_pct,
    invalid_key_tables,
    load_report,
)
from data_profiler.tables import TableRef, TableSpec


def _result(total, unique, uniqueness=None, nulls=None, table="orders"):
    result = TableResult(TableRef("db", "sch", table))
    result.metrics = {"total_rows": total, "unique_rows": unique}
    if uniqueness is not None:
        result.metrics["pk_uniqueness"] = uniqueness
    result.nulls = dict(nulls or {})
    return result


def _row(result, keys=("pk1", "pk2")):
    spec = TableSpec(result.ref, keys=keys, columns=keys)
    frame, _ = build_report({result.ref.full_path: result}, [spec])
    return frame.iloc[0]


def test_header_order():
    frame, _ = build_report({}, [])
    assert tuple(frame.columns) == REPORT_COLUMNS


def test_duplicates_true_when_counts_equal():
    assert bool(_row(_result(100, 100, 100, {"pk1": 0}), ("pk1",))["duplicates"]) is True


def test_duplicates_false_when_rows_repeat():
    assert bool(_row(_result(100, 80, 80, {"pk1": 0}), ("pk1",))["duplicates"]) is False


def test_repeated_rows_with_holding_key():
    row = _row(_result(100, 80, 80, {"pk1": 0}), ("pk1",))
    assert bool(row["is_valid_pk"]) is True
    assert bool(row["duplicates"]) is False


def test_key_repeats():
    assert bool(_row(_result(100, 80, 75, {"pk1": 0}), ("pk1",))["is_valid_pk"]) is False


def test_pk_tested_in_model_order():
    row = _row(_result(10, 10, 10, {"pk2": 0, "pk1": 0}))
    assert row["pk_tested"] == "pk1, pk2"


def test_pct_nulls_pk():
    row = _row(_result(200, 200, 200, {"pk1": 8, "pk2": 4}))
    assert row["pct_nulls_pk"] == "3%"


def test_nulls_pk_con_ordered():
    row = _row(_result(200, 200, 200, {"pk1": 4, "pk2": 8}))
    assert row["nulls_pk_con"] == "pk2: 4% | pk1: 2%"


def test_nulls_pk_con_ties_by_name():
    row = _row(_result(200, 200, 200, {"pk2": 4, "pk1": 4}))
    assert row["nulls_pk_con"] == "pk1: 2% | pk2: 2%"


def test_zero_unique_rows():
    row = _row(_result(0, 0, 0, {"pk1": 0}), ("pk1",))
    assert row["pct_nulls_pk"] == "0%"


def test_format_pct():
    assert format_pct(4.166666) == "4.17%"
    assert format_pct(3.0) == "3%"
    assert format_pct(2.5) == "2.5%"


def test_table_without_keys_has_empty_key_columns():
    result = _result(3, 2, table="logs")
    spec = TableSpec(result.ref, keys=(), columns=("m",))
    frame, _ = build_report({result.ref.full_path: result}, [spec])
    row = frame.iloc[0]
    for column in ("pk_tested", "pk_uniqueness", "pct_nulls_pk", "is_valid_pk", "nulls_pk_con"):
        assert row[column] is None or str(row[column]) in {"<NA>", "nan", "None"}


def test_missing_tables_are_named():
    result = _result(1, 1, 1, {"pk1": 0})
    tables = [
        TableSpec(result.ref, keys=("pk1",), columns=("pk1",)),
        TableSpec(TableRef("db", "sch", "returns"), keys=("id",), columns=("id",)),
    ]
    frame, missing = build_report({result.ref.full_path: result}, tables)
    assert len(frame) == 1
    assert missing == ["db.sch.returns"]


def _write_csv(path, rows):
    with path.open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["DB", "SCHEMA", "TABLE", "MODE", "METRIC_NAME", "COLUMN_NAME", "METRIC_VALUE"])
        writer.writerows(rows)


def test_create_report_from_csvs_and_invalid_tables(tmp_path):
    folder = tmp_path / "sales" / "conn_env" / "data_profile_odbc_safe"
    folder.mkdir(parents=True)
    _write_csv(
        folder / "duckdb_safe_a.csv",
        [
            ["", "sales", "orders", "safe", "total_rows", "", "7"],
            ["", "sales", "orders", "safe", "unique_rows", "", "5"],
            ["", "sales", "orders", "safe", "pk_uniqueness", "", "4"],
            ["", "sales", "orders", "safe", "nulls_pk", "pk1", "1"],
            ["", "sales", "orders", "safe", "nulls_pk", "pk2", "1"],
        ],
    )
    _write_csv(
        folder / "duckdb_safe_b.csv",
        [
            ["", "sales", "logs", "safe", "total_rows", "", "3"],
            ["", "sales", "logs", "safe", "unique_rows", "", "2"],
        ],
    )
    orders = TableSpec(TableRef(None, "sales", "orders"), ("pk1", "pk2"), ("pk1", "pk2", "att1"))
    logs = TableSpec(TableRef(None, "sales", "logs"), (), ("message",))

    report = create_report("sales", "safe", [orders, logs], root=tmp_path)
    saved = (
        tmp_path / "sales" / "conn_env" / "data_profile_analysis" / "data_profile_report_safe.csv"
    )
    assert saved.exists()
    assert len(report.frame) == 2 and report.missing == []
    orders_row = report.frame[report.frame["table"] == "orders"].iloc[0]
    assert orders_row["pct_nulls_pk"] == "20%"
    assert orders_row["nulls_pk_con"] == "pk1: 20% | pk2: 20%"
    assert bool(orders_row["is_valid_pk"]) is False

    loaded = load_report("sales", "safe", root=tmp_path)
    assert invalid_key_tables(loaded, [orders, logs]) == [orders]


def test_create_report_without_results(tmp_path):
    with pytest.raises(AnalysisError, match="Run the generated SQL first"):
        create_report("sales", "safe", [], root=tmp_path)
