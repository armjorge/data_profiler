import pytest

from data_profiler.dialects import UnsupportedProviderError
from data_profiler.profiling import write_profile_sql, write_variation_sql
from data_profiler.tables import TableRef, TableSpec


def _tables(count, key="id"):
    return [
        TableSpec(TableRef("db", "sch", f"t{index:02d}"), keys=(key,), columns=(key, "value"))
        for index in range(count)
    ]


def test_25_tables_make_3_files_in_model_folder(tmp_path):
    result = write_profile_sql("sales", "duckdb", "not_safe", _tables(25), root=tmp_path)
    assert result.folder == tmp_path / "sales" / "data_profile_sql"
    assert len(result.files) == 3
    sizes = [path.read_text().count("'total_rows'") for path in result.files]
    assert sizes == [10, 10, 5]
    assert all(path.name.startswith("duckdb_not_safe_") and path.suffix == ".sql" for path in result.files)


def test_same_inputs_give_same_names(tmp_path):
    first = write_profile_sql("sales", "snowflake", "safe", _tables(12), root=tmp_path)
    second = write_profile_sql("sales", "snowflake", "safe", _tables(12), root=tmp_path)
    assert [path.name for path in first.files] == [path.name for path in second.files]
    assert second.removed == []
    assert len(list(second.folder.glob("*.sql"))) == 2


def test_key_change_renames_and_removes_stale_file_of_same_mode(tmp_path):
    write_profile_sql("sales", "duckdb", "not_safe", _tables(3), root=tmp_path)
    old = write_profile_sql("sales", "duckdb", "safe", _tables(3), root=tmp_path)
    new = write_profile_sql("sales", "duckdb", "safe", _tables(3, key="other"), root=tmp_path)
    assert old.files[0].name != new.files[0].name
    assert new.removed == old.files
    names = sorted(path.name for path in new.folder.glob("*.sql"))
    assert len(names) == 2
    assert any(name.startswith("duckdb_not_safe_") for name in names)


def test_tables_without_keys_are_listed(tmp_path):
    tables = _tables(2) + [TableSpec(TableRef("db", "sch", "logs"), keys=(), columns=("m",))]
    result = write_profile_sql("sales", "duckdb", "safe", tables, root=tmp_path)
    assert result.tables_without_keys == ["db.sch.logs"]


def test_unsupported_provider_writes_nothing(tmp_path):
    with pytest.raises(UnsupportedProviderError, match="PostgreSQL"):
        write_profile_sql("sales", "postgresql", "safe", _tables(2), root=tmp_path)
    assert not (tmp_path / "sales").exists()


def test_variation_files(tmp_path):
    result = write_variation_sql("sales", "snowflake", "safe", _tables(3), root=tmp_path)
    assert result.folder == tmp_path / "sales" / "variations_sql"
    assert result.files[0].name.startswith("snowflake_safe_")
    assert "BOOLAND_AGG" in result.files[0].read_text()
