from io import BytesIO

import duckdb
import pytest
from openpyxl import load_workbook

from data_profiler.catalog.connection import connect, target_from_url
from data_profiler.catalog.details import DetailRow, list_details, save_details
from data_profiler.catalog.models import create_model
from data_profiler.catalog.relations import (
    LinkError,
    add_link,
    import_references,
    list_links,
    picker_options,
    remove_link,
)
from data_profiler.catalog.template import build_template, read_template


@pytest.fixture
def catalog(tmp_path):
    catalog = connect(target_from_url(str(tmp_path / "db_modeling.duckdb")))
    yield catalog
    catalog.close()


COLUMNS = {
    "sales.orders": ["pk1", "pk2", "customer_id", "parent_id"],
    "sales.items": ["item_id", "order_pk1", "order_pk2", "name"],
    "sales.customers": ["customer_id", "name", "region"],
}


@pytest.fixture
def model(catalog):
    model = create_model(catalog, "sales", "duckdb")
    rows = [
        DetailRow(table_name=path.split(".")[1], schema_name="sales", column_name=column)
        for path, columns in COLUMNS.items()
        for column in columns
    ]
    save_details(catalog, model.data_model_id, rows)
    return model


def _key(model, path, column):
    schema, table = path.split(".")
    return DetailRow(table, column, schema_name=schema).key(model.data_model_id)


def _rows(catalog, where="TRUE"):
    return catalog.connection.execute(
        f"SELECT relationship_id, pair_order, is_active FROM {catalog.table('data_model_relations')} "
        f"WHERE {where} ORDER BY pair_order"
    ).fetchall()


# Links


def test_one_pair_link(catalog, model):
    link = add_link(
        catalog, model.data_model_id, _key(model, "sales.items", "order_pk1"), _key(model, "sales.orders", "pk1")
    )
    assert link.pair_order == 1
    (stored,) = list_links(catalog, model.data_model_id)
    assert stored.label == "sales.items.order_pk1 -> sales.orders.pk1"


def test_two_column_relationship(catalog, model):
    first = add_link(
        catalog, model.data_model_id, _key(model, "sales.items", "order_pk1"), _key(model, "sales.orders", "pk1")
    )
    second = add_link(
        catalog,
        model.data_model_id,
        _key(model, "sales.items", "order_pk2"),
        _key(model, "sales.orders", "pk2"),
        first.relationship_id,
    )
    assert second.pair_order == 2
    assert {link.relationship_id for link in list_links(catalog, model.data_model_id)} == {first.relationship_id}


def test_one_column_with_two_relationships(catalog, model):
    source = _key(model, "sales.orders", "customer_id")
    first = add_link(catalog, model.data_model_id, source, _key(model, "sales.customers", "customer_id"))
    second = add_link(catalog, model.data_model_id, source, _key(model, "sales.items", "item_id"))
    assert first.relationship_id != second.relationship_id
    assert len(list_links(catalog, model.data_model_id)) == 2


def test_remove_keeps_history(catalog, model):
    link = add_link(
        catalog, model.data_model_id, _key(model, "sales.items", "order_pk1"), _key(model, "sales.orders", "pk1")
    )
    remove_link(
        catalog, model.data_model_id, link.relationship_id, link.source.attribute_pk, link.target.attribute_pk
    )
    assert list_links(catalog, model.data_model_id) == []
    assert _rows(catalog) == [(link.relationship_id, 1, False)]


def test_link_to_column_that_left_the_model_is_not_listed(catalog, model):
    add_link(
        catalog, model.data_model_id, _key(model, "sales.items", "order_pk1"), _key(model, "sales.orders", "pk1")
    )
    catalog.connection.execute(
        f"UPDATE {catalog.table('data_model_details')} SET is_active = FALSE "
        "WHERE table_name = 'orders' AND column_name = 'pk1'"
    )
    assert list_links(catalog, model.data_model_id) == []


# Rules


def test_own_table_is_refused(catalog, model):
    with pytest.raises(LinkError, match="its own table"):
        add_link(
            catalog,
            model.data_model_id,
            _key(model, "sales.orders", "parent_id"),
            _key(model, "sales.orders", "pk1"),
        )


def test_column_outside_the_model_is_refused(catalog, model):
    other = create_model(catalog, "hr", "duckdb")
    save_details(catalog, other.data_model_id, [DetailRow("employees", "id", schema_name="hr")])
    foreign = DetailRow("employees", "id", schema_name="hr").key(other.data_model_id)
    with pytest.raises(LinkError, match="reference column is not an active column"):
        add_link(catalog, model.data_model_id, _key(model, "sales.items", "order_pk1"), foreign)


def test_relationship_keeps_one_table_pair(catalog, model):
    link = add_link(
        catalog, model.data_model_id, _key(model, "sales.items", "order_pk1"), _key(model, "sales.orders", "pk1")
    )
    with pytest.raises(LinkError, match="links sales.items to sales.orders"):
        add_link(
            catalog,
            model.data_model_id,
            _key(model, "sales.items", "name"),
            _key(model, "sales.customers", "name"),
            link.relationship_id,
        )


def test_column_repeated_in_relationship_is_refused(catalog, model):
    link = add_link(
        catalog, model.data_model_id, _key(model, "sales.items", "order_pk1"), _key(model, "sales.orders", "pk1")
    )
    with pytest.raises(LinkError, match="order_pk1 is already in that relationship"):
        add_link(
            catalog,
            model.data_model_id,
            _key(model, "sales.items", "order_pk1"),
            _key(model, "sales.orders", "pk2"),
            link.relationship_id,
        )
    with pytest.raises(LinkError, match="pk1 is already in that relationship"):
        add_link(
            catalog,
            model.data_model_id,
            _key(model, "sales.items", "order_pk2"),
            _key(model, "sales.orders", "pk1"),
            link.relationship_id,
        )


def test_duplicate_link_is_refused(catalog, model):
    source, target = _key(model, "sales.items", "order_pk1"), _key(model, "sales.orders", "pk1")
    add_link(catalog, model.data_model_id, source, target)
    with pytest.raises(LinkError, match="already linked"):
        add_link(catalog, model.data_model_id, source, target)


# Picker


def test_picker_excludes_own_table_and_other_models(catalog, model):
    other = create_model(catalog, "hr", "duckdb")
    save_details(catalog, other.data_model_id, [DetailRow("employees", "id", schema_name="hr")])
    details = list_details(catalog, model.data_model_id)
    source = next(row for row in details if row.label == "sales.orders.customer_id")
    options = picker_options(details, [], source)
    assert [option.ref.full_path for option in options] == ["sales.customers", "sales.items"]
    assert [row.column_name for row in options[0].columns] == ["customer_id", "name", "region"]


def test_picker_lists_relationships_between_the_two_tables(catalog, model):
    link = add_link(
        catalog, model.data_model_id, _key(model, "sales.items", "order_pk1"), _key(model, "sales.orders", "pk1")
    )
    details = list_details(catalog, model.data_model_id)
    source = next(row for row in details if row.label == "sales.items.order_pk2")
    options = {option.ref.full_path: option for option in picker_options(details, list_links(catalog, model.data_model_id), source)}
    assert [rid for rid, _ in options["sales.orders"].relationships] == [link.relationship_id]
    assert options["sales.customers"].relationships == ()


# Template references


def _template(*rows):
    workbook = load_workbook(BytesIO(build_template()))
    for row in rows:
        workbook.active.append(row)
    buffer = BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def _import(catalog, model, content):
    imported = read_template(content)
    save_details(catalog, model.data_model_id, imported.rows, keep_empty=True)
    return import_references(catalog, model.data_model_id, imported.references)


def test_template_reference_becomes_relationship(catalog, model):
    content = _template(["sales.items", None, None, "order_pk1", None, None, None, "yes", "orders", "pk1"])
    result = _import(catalog, model, content)
    assert result.added == 1 and result.rejected == []
    (link,) = list_links(catalog, model.data_model_id)
    assert link.label == "sales.items.order_pk1 -> sales.orders.pk1"

    again = _import(catalog, model, content)
    assert again.added == 0 and again.unchanged == 1


def test_template_reference_errors(catalog, model):
    content = _template(
        ["sales.items", None, None, "order_pk1", None, None, None, "yes", "orders", "missing"],
        ["sales.orders", None, None, "parent_id", None, None, None, "yes", "sales.orders", "pk1"],
        ["sales.items", None, None, "name", None, None, None, "yes"],
    )
    result = _import(catalog, model, content)
    assert result.added == 0
    messages = dict(result.rejected)
    assert "missing" in messages[2]
    assert "its own table" in messages[3]
    assert "reference_table is required" in messages[4]


def test_template_without_is_fk_keeps_links(catalog, model):
    _import(catalog, model, _template(["sales.items", None, None, "order_pk1", None, None, None, "yes", "orders", "pk1"]))
    _import(catalog, model, _template(["sales.items", None, None, "order_pk1", None, None, None, "no"]))
    assert len(list_links(catalog, model.data_model_id)) == 1


# Upgrade


def _legacy_catalog(path):
    connection = duckdb.connect(str(path))
    connection.execute("CREATE SCHEMA schema_modeling")
    connection.execute(
        """
        CREATE TABLE schema_modeling.data_model_name (
            data_model_id VARCHAR NOT NULL, model_name VARCHAR NOT NULL,
            sql_provider VARCHAR NOT NULL, is_active BOOLEAN NOT NULL, load_date TIMESTAMP NOT NULL
        )
        """
    )
    connection.execute(
        """
        CREATE TABLE schema_modeling.data_model_details (
            data_model_id VARCHAR NOT NULL, database_name VARCHAR, schema_name VARCHAR,
            table_name VARCHAR NOT NULL, column_name VARCHAR NOT NULL,
            column_description VARCHAR, column_type VARCHAR, is_pk BOOLEAN NOT NULL,
            is_fk BOOLEAN NOT NULL, reference_table VARCHAR, reference_column VARCHAR,
            column_order INTEGER NOT NULL, is_active BOOLEAN NOT NULL, load_date TIMESTAMP NOT NULL
        )
        """
    )
    connection.execute(
        "INSERT INTO schema_modeling.data_model_name VALUES ('m1', 'sales', 'duckdb', TRUE, '2026-01-01')"
    )
    rows = [
        ("orders", "order_id", False, None, None, 1, "2026-01-01"),
        ("orders", "parent_id", True, "orders", "order_id", 2, "2026-01-01"),
        ("items", "order_id", True, "sales.orders", "order_id", 3, "2026-01-01"),
        ("items", "lost", True, "nowhere", "id", 4, "2026-01-01"),
        ("items", "Name", False, None, None, 5, "2026-01-01"),
        ("items", "name", False, None, None, 6, "2026-02-01"),
    ]
    for table, column, is_fk, ref_table, ref_column, order, stamp in rows:
        connection.execute(
            "INSERT INTO schema_modeling.data_model_details VALUES "
            "('m1', NULL, 'sales', ?, ?, NULL, NULL, FALSE, ?, ?, ?, ?, TRUE, ?)",
            [table, column, is_fk, ref_table, ref_column, order, stamp],
        )
    connection.close()


def test_upgrade_copies_valid_legacy_foreign_keys_once(tmp_path):
    path = tmp_path / "legacy.duckdb"
    _legacy_catalog(path)

    first = connect(target_from_url(str(path)))
    links = list_links(first, "m1")
    assert [link.label for link in links] == ["sales.items.order_id -> sales.orders.order_id"]
    assert first.connection.execute(
        f"SELECT COUNT(*) FROM {first.table('data_model_details')} WHERE attribute_pk IS NULL"
    ).fetchone()[0] == 0
    names = [row.column_name for row in list_details(first, "m1") if row.table_name == "items"]
    assert names.count("name") + names.count("Name") == 1 and "name" in names
    save_details(first, "m1", [DetailRow("orders", "new", schema_name="sales")])
    first.close()

    second = connect(target_from_url(str(path)))
    assert len(list_links(second, "m1")) == 1
    assert second.connection.execute(
        f"SELECT COUNT(*) FROM {second.table('data_model_relations')}"
    ).fetchone()[0] == 1
    second.close()
