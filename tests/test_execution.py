import csv

import duckdb
import pytest

from data_profiler.execution import (
    ExecutionSetupError,
    connection_dir_name,
    connection_string,
    default_query_timeout_seconds,
    mask_secrets,
    resolve_connection_string,
    result_folder,
    run_files,
    sql_files,
)


class FakeCursor:
    def __init__(self, connection):
        self.connection = connection
        self.description = None
        self._rows = []

    def execute(self, sql):
        result = self.connection.execute(sql)
        self.description = result.description
        self._rows = result.fetchall()

    def fetchall(self):
        return self._rows


class FakeConnection:
    def __init__(self, connection):
        self.connection = connection
        self.closed = False

    def cursor(self):
        return FakeCursor(self.connection)

    def close(self):
        self.closed = True


def test_connection_string_from_dsn_or_full_string():
    assert connection_string("snowflake", {"odbc_snowflake": "SF"}) == "DSN=SF"
    full = "Driver=DuckDB Driver;Database=x.duckdb"
    assert connection_string("duckdb", {"odbc_duckdb": full}) == full


def test_missing_setting_names_variable():
    with pytest.raises(ExecutionSetupError, match="odbc_snowflake"):
        connection_string("snowflake", {})


def test_mask_secrets():
    text = "failed for Driver=X;UID=me;PWD=hunter22;token=abcd1234 and hunter22"
    masked = mask_secrets(text, ["hunter22"])
    assert "hunter22" not in masked and "abcd1234" not in masked
    assert "UID=me" in masked


def test_failure_does_not_stop_run(tmp_path):
    folder = tmp_path / "sql"
    folder.mkdir()
    files = []
    for name, sql in [
        ("duckdb_safe_aaa.sql", "SELECT 1 AS Metric_Value;"),
        ("duckdb_safe_bbb.sql", "SELECT * FROM missing_table;"),
        ("duckdb_safe_ccc.sql", "SELECT 'x' AS db, 2 AS metric_value;"),
    ]:
        path = folder / name
        path.write_text(sql)
        files.append(path)

    fake = FakeConnection(duckdb.connect())
    seen = []
    out_dir = tmp_path / "out"
    summary = run_files(files, out_dir, lambda: fake, on_progress=lambda i, n, r: seen.append((i, n)))

    assert summary.succeeded == 2 and summary.failed == 1
    assert seen == [(1, 3), (2, 3), (3, 3)]
    assert fake.closed
    failed = summary.results[1]
    assert failed.csv_file is None and "missing_table" in failed.error
    assert sorted(path.name for path in out_dir.iterdir()) == ["duckdb_safe_aaa.csv", "duckdb_safe_ccc.csv"]
    with (out_dir / "duckdb_safe_aaa.csv").open() as handle:
        assert list(csv.reader(handle)) == [["metric_value"], ["1"]]


def test_connection_failure_is_masked(tmp_path):
    path = tmp_path / "duckdb_safe_aaa.sql"
    path.write_text("SELECT 1")

    def broken():
        raise RuntimeError("cannot login with PWD=s3cretpw")

    summary = run_files([path], tmp_path / "out", broken, secrets=["s3cretpw"])
    assert summary.failed == 1
    assert "s3cretpw" not in summary.results[0].error


def test_sql_files_and_result_folder(tmp_path):
    folder = tmp_path / "sales" / "data_profile_sql"
    folder.mkdir(parents=True)
    for name in ("duckdb_safe_1.sql", "duckdb_not_safe_2.sql", "notes.sql"):
        (folder / name).write_text("SELECT 1")
    assert [path.name for path in sql_files("sales", "safe", tmp_path)] == ["duckdb_safe_1.sql"]
    assert [path.name for path in sql_files("sales", "not_safe", tmp_path)] == ["duckdb_not_safe_2.sql"]
    assert result_folder("sales", "safe", tmp_path) == (
        tmp_path / "sales" / "conn_env" / "data_profile_odbc_safe"
    )
    assert result_folder("sales", "safe", tmp_path, connection_id="prod") == (
        tmp_path / "sales" / "conn_prod" / "data_profile_odbc_safe"
    )


def test_result_folder_prefers_legacy_when_present(tmp_path):
    legacy = tmp_path / "sales" / "data_profile_odbc_safe"
    legacy.mkdir(parents=True)
    assert result_folder("sales", "safe", tmp_path) == legacy
    assert result_folder("sales", "safe", tmp_path, connection_id="prod") == (
        tmp_path / "sales" / "conn_prod" / "data_profile_odbc_safe"
    )


def test_resolve_connection_string_prefers_catalog():
    assert resolve_connection_string("snowflake", dsn_or_conn="ProdDSN") == "DSN=ProdDSN"
    assert resolve_connection_string(
        "snowflake", dsn_or_conn=None, env={"odbc_snowflake": "EnvDSN"}
    ) == "DSN=EnvDSN"


def test_default_query_timeout_seconds():
    assert default_query_timeout_seconds({}) == 900
    assert default_query_timeout_seconds({"odbc_query_timeout_seconds": "30"}) == 30
    assert default_query_timeout_seconds({"odbc_query_timeout_seconds": "bad"}) == 900


def test_connection_dir_name_sanitizes():
    assert connection_dir_name(None) == "conn_env"
    assert connection_dir_name("a/b c") == "conn_a_b_c"


def test_pending_sql_files(tmp_path):
    import time

    from data_profiler.execution import pending_sql_files

    sql_dir = tmp_path / "sql"
    out_dir = tmp_path / "out"
    sql_dir.mkdir()
    out_dir.mkdir()
    never = sql_dir / "a.sql"
    never.write_text("select 1")
    newer = sql_dir / "b.sql"
    newer.write_text("select 2")
    csv_b = out_dir / "b.csv"
    csv_b.write_text("x\n1\n")
    time.sleep(0.05)
    newer.write_text("select 2 updated")
    current = sql_dir / "c.sql"
    current.write_text("select 3")
    csv_c = out_dir / "c.csv"
    csv_c.write_text("x\n1\n")
    pending = pending_sql_files([never, newer, current], out_dir)
    assert [path.name for path in pending] == ["a.sql", "b.sql"]


def test_pending_is_per_connection(tmp_path):
    from data_profiler.execution import pending_sql_files

    sql = tmp_path / "q.sql"
    sql.write_text("select 1")
    prod = result_folder("sales", "safe", tmp_path, connection_id="prod")
    prod.mkdir(parents=True)
    (prod / "q.csv").write_text("x\n1\n")
    dev = result_folder("sales", "safe", tmp_path, connection_id="dev")
    assert pending_sql_files([sql], prod) == []
    assert pending_sql_files([sql], dev) == [sql]


def test_timeout_skips_to_next_file(tmp_path):
    import time

    folder = tmp_path / "sql"
    folder.mkdir()
    first = folder / "duckdb_safe_aaa.sql"
    first.write_text("SELECT 1 AS metric_value;")
    second = folder / "duckdb_safe_bbb.sql"
    second.write_text("SELECT 2 AS metric_value;")

    class HungCursor(FakeCursor):
        def execute(self, sql):
            if "SELECT 1" in sql:
                time.sleep(5)
            return super().execute(sql)

    class HungConnection(FakeConnection):
        def cursor(self):
            return HungCursor(self.connection)

    hung = HungConnection(duckdb.connect())
    out_dir = tmp_path / "out"
    summary = run_files([first, second], out_dir, lambda: hung, timeout_seconds=1)
    assert summary.failed == 1 and summary.succeeded == 1
    assert "timed out" in summary.results[0].error.lower()
    assert summary.results[0].csv_file is None
    assert (out_dir / "duckdb_safe_bbb.csv").exists()
    assert hung.closed

