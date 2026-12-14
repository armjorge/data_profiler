from io import BytesIO

import pytest
from openpyxl import Workbook, load_workbook

from data_profiler.catalog.connection import (
    CatalogConnectionError,
    configured_target,
    connect,
    persist_hint,
    target_from_url,
)
from data_profiler.catalog.details import (
    DetailRow,
    attribute_key,
    history,
    list_details,
    model_tables,
    save_details,
)
from data_profiler.catalog.models import ModelError, create_model, list_models, update_model
from data_profiler.catalog.template import (
    REQUIRED_HEADERS,
    TEMPLATE_HEADERS,
    build_template,
    read_template,
)
from data_profiler.tables import TablePathError, TableRef, parse_table_path


@pytest.fixture
def catalog(tmp_path):
    catalog = connect(target_from_url(str(tmp_path / "db_modeling.duckdb")))
    yield catalog
    catalog.close()


def _count(catalog, table, where="TRUE"):
    return catalog.connection.execute(
        f"SELECT COUNT(*) FROM {catalog.table(table)} WHERE {where}"
    ).fetchone()[0]


# Connection


def test_target_from_url():
    assert target_from_url("md:db_modeling").kind == "motherduck"
    assert target_from_url("md:db_modeling").database == "db_modeling"
    local = target_from_url("./db_modeling.duckdb")
    assert local.kind == "local" and local.database == "db_modeling"


def test_configured_target_reads_duckdburl():
    assert configured_target({}) is None
    assert configured_target({"duckdburl": "md:other"}).location == "other"


def test_persist_hint_mentions_token_for_motherduck():
    hint = persist_hint(target_from_url("md:db_modeling"))
    assert "duckdburl=md:db_modeling" in hint
    assert "motherduck_token=" in hint


def test_motherduck_without_token_fails():
    with pytest.raises(CatalogConnectionError, match="token is required"):
        connect(target_from_url("md:db_modeling"), token=None)


def test_connect_creates_catalog_tables(catalog):
    assert _count(catalog, "data_model_name") == 0
    assert _count(catalog, "data_model_details") == 0
    assert _count(catalog, "data_model_relations") == 0


def test_reconnect_keeps_existing_rows(tmp_path):
    path = str(tmp_path / "db_modeling.duckdb")
    first = connect(target_from_url(path))
    create_model(first, "sales", "duckdb")
    first.close()
    second = connect(target_from_url(path))
    assert [model.model_name for model in list_models(second)] == ["sales"]
    second.close()


# Models


def test_create_model(catalog):
    model = create_model(catalog, "sales", "Snowflake")
    assert model.sql_provider == "snowflake"
    assert len(model.data_model_id) == 36
    assert list_models(catalog) == [model]


def test_duplicate_active_name_is_refused(catalog):
    create_model(catalog, "sales", "duckdb")
    with pytest.raises(ModelError, match="taken"):
        create_model(catalog, "Sales", "duckdb")


def test_unknown_provider_is_refused(catalog):
    with pytest.raises(ModelError, match="sql_provider"):
        create_model(catalog, "sales", "oracle")


def test_postgresql_can_be_recorded(catalog):
    assert create_model(catalog, "pg", "postgresql").sql_provider == "postgresql"


def test_provider_change_keeps_id_and_history(catalog):
    model = create_model(catalog, "sales", "snowflake")
    updated = update_model(catalog, model.data_model_id, "sales", "duckdb")
    assert updated.data_model_id == model.data_model_id
    assert updated.sql_provider == "duckdb"
    assert _count(catalog, "data_model_name") == 2
    assert _count(catalog, "data_model_name", "is_active") == 1


# Details


def _row(column, **values):
    return DetailRow(table_name="orders", schema_name="sales", column_name=column, **values)


def test_change_keeps_history(catalog):
    model = create_model(catalog, "sales", "duckdb")
    save_details(catalog, model.data_model_id, [_row("order_id", column_description="old")])
    result = save_details(
        catalog, model.data_model_id, [_row("order_id", column_description="new")]
    )
    assert result.inserted == 1
    rows = history(catalog, model.data_model_id)
    assert [(row[4], row[11]) for row in rows] == [("old", False), ("new", True)]
    assert list_details(catalog, model.data_model_id)[0].column_description == "new"


def test_save_without_changes_adds_nothing(catalog):
    model = create_model(catalog, "sales", "duckdb")
    save_details(catalog, model.data_model_id, [_row("order_id", is_pk=True)])
    result = save_details(catalog, model.data_model_id, [_row("order_id", is_pk=True)])
    assert result.inserted == 0 and result.unchanged == 1
    assert _count(catalog, "data_model_details") == 1


def test_load_date_is_gmt_minus_6(catalog):
    from datetime import datetime, timedelta, timezone

    model = create_model(catalog, "sales", "duckdb")
    save_details(catalog, model.data_model_id, [_row("order_id")])
    stored = history(catalog, model.data_model_id)[0][-1]
    expected = datetime.now(timezone(timedelta(hours=-6))).replace(tzinfo=None)
    assert abs((expected - stored).total_seconds()) < 60


def test_bulk_fill_marks_several_keys(catalog):
    model = create_model(catalog, "sales", "duckdb")
    save_details(catalog, model.data_model_id, [_row(name) for name in ("a", "b", "c", "d")])
    current = list_details(catalog, model.data_model_id)
    from dataclasses import replace

    selected = [replace(row, is_pk=True) for row in current if row.column_name in {"a", "b", "c"}]
    result = save_details(catalog, model.data_model_id, selected)
    assert result.inserted == 3
    keys = [row.column_name for row in list_details(catalog, model.data_model_id) if row.is_pk]
    assert keys == ["a", "b", "c"]


def test_attribute_key_rules():
    key = attribute_key("m1", "db", "sales", "orders", "id")
    assert key == attribute_key("m1", "DB", "Sales", "ORDERS", "Id")
    assert key != attribute_key("m2", "db", "sales", "orders", "id")
    assert attribute_key("m1", None, None, "ab", "c") != attribute_key("m1", None, None, "a", "bc")
    assert attribute_key("m1", None, "s", "t", "c") == attribute_key("m1", "", "s", "t", "c")


def test_attribute_key_is_the_same_across_versions(catalog):
    model = create_model(catalog, "sales", "duckdb")
    save_details(catalog, model.data_model_id, [_row("order_id", column_description="old")])
    save_details(catalog, model.data_model_id, [_row("order_id", column_description="new")])
    keys = catalog.connection.execute(
        f"SELECT DISTINCT attribute_pk FROM {catalog.table('data_model_details')}"
    ).fetchall()
    assert keys == [(_row("order_id").key(model.data_model_id),)]


def test_case_only_difference_updates_the_same_column(catalog):
    model = create_model(catalog, "sales", "duckdb")
    save_details(catalog, model.data_model_id, [_row("customer_id")])
    upper = DetailRow(table_name="ORDERS", schema_name="SALES", column_name="CUSTOMER_ID")
    assert save_details(catalog, model.data_model_id, [upper]).inserted == 1
    (active,) = list_details(catalog, model.data_model_id)
    assert active.column_name == "CUSTOMER_ID"
    assert _count(catalog, "data_model_details", "NOT is_active") == 1


def test_new_rows_leave_legacy_foreign_key_fields_null(catalog):
    model = create_model(catalog, "sales", "duckdb")
    save_details(catalog, model.data_model_id, [_row("order_id")])
    assert catalog.connection.execute(
        f"SELECT is_fk, reference_table, reference_column FROM {catalog.table('data_model_details')}"
    ).fetchall() == [(None, None, None)]


def test_keep_empty_import_does_not_clear(catalog):
    model = create_model(catalog, "sales", "duckdb")
    save_details(catalog, model.data_model_id, [_row("order_id", column_description="kept", is_pk=True)])
    result = save_details(catalog, model.data_model_id, [_row("order_id")], keep_empty=True)
    assert result.unchanged == 1
    row = list_details(catalog, model.data_model_id)[0]
    assert row.column_description == "kept" and row.is_pk is True


def test_model_tables_keeps_model_order(catalog):
    model = create_model(catalog, "sales", "duckdb")
    save_details(
        catalog,
        model.data_model_id,
        [_row("pk2", is_pk=True), _row("att1"), _row("pk1", is_pk=True)],
    )
    (spec,) = model_tables(list_details(catalog, model.data_model_id))
    assert spec.keys == ("pk2", "pk1")
    assert spec.non_key_columns == ("att1",)


# Table paths


def test_full_path_in_one_value():
    assert parse_table_path("db1.sch1.orders") == TableRef("db1", "sch1", "orders")


def test_split_columns_give_same_ref():
    assert parse_table_path("orders", "db1", "sch1") == parse_table_path("db1.sch1.orders")


def test_schema_and_table():
    assert parse_table_path("sch1.orders", "db1") == TableRef("db1", "sch1", "orders")


def test_conflicting_parts_are_rejected():
    with pytest.raises(TablePathError):
        parse_table_path("db1.sch1.orders", schema="other")
    with pytest.raises(TablePathError):
        parse_table_path("a..b")


# Template


def test_template_has_headers_and_marks_required():
    workbook = load_workbook(BytesIO(build_template()))
    sheet = workbook.active
    headers = [cell.value for cell in sheet[1]]
    assert tuple(headers) == TEMPLATE_HEADERS
    assert sheet.max_row == 1
    required = [cell.value for cell in sheet[1] if cell.comment is not None]
    assert tuple(required) == REQUIRED_HEADERS


def test_template_round_trip(catalog):
    workbook = load_workbook(BytesIO(build_template()))
    sheet = workbook.active
    sheet.append(["db1.sales.orders", None, None, "order_id", "Order key", "INTEGER", "yes", "no"])
    sheet.append(["orders", "db1", "sales", "amount"])
    sheet.append(["db1.sales.orders"])
    sheet.append([None, None, None, "orphan"])
    buffer = BytesIO()
    workbook.save(buffer)

    result = read_template(buffer.getvalue())
    assert result.rejected == [(4, "column_name is required"), (5, "table is required")]
    assert [row.column_name for row in result.rows] == ["order_id", "amount"]
    assert result.rows[0].is_pk is True and result.references == []
    assert result.rows[1].ref == TableRef("db1", "sales", "orders")

    model = create_model(catalog, "sales", "duckdb")
    saved = save_details(catalog, model.data_model_id, result.rows, keep_empty=True)
    assert saved.inserted == 2
    stored = list_details(catalog, model.data_model_id)
    assert stored[1].is_pk is False and stored[1].column_description is None


def test_minimal_template_rows():
    workbook = Workbook()
    workbook.active.append(["table", "column_name"])
    workbook.active.append(["orders", "id"])
    buffer = BytesIO()
    workbook.save(buffer)
    (row,) = read_template(buffer.getvalue()).rows
    assert row.table_name == "orders" and row.is_pk is None
