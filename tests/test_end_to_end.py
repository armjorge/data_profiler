"""Cases 1 to 5 through the Streamlit pages on a local DuckDB catalog and warehouse."""

import csv
from io import BytesIO
from pathlib import Path

import duckdb
import pytest
from openpyxl import load_workbook
from streamlit.testing.v1 import AppTest

from data_profiler.catalog.connection import connect, target_from_url
from data_profiler.catalog.details import save_details
from data_profiler.catalog.template import build_template, read_template

PAGES = Path(__file__).resolve().parents[1] / "app" / "pages"


def _has_duckdb_odbc() -> bool:
    try:
        import pyodbc

        return "DuckDB Driver" in pyodbc.drivers()
    except Exception:
        return False


def _page(name: str) -> AppTest:
    return AppTest.from_file(str(PAGES / name), default_timeout=60)


def _no_exceptions(at: AppTest) -> None:
    assert not [error.value for error in at.exception]


def _widget(widgets, label):
    return next(widget for widget in widgets if widget.label == label)


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    warehouse = tmp_path / "warehouse.duckdb"
    connection = duckdb.connect(str(warehouse))
    connection.execute("CREATE SCHEMA sales")
    connection.execute(
        """CREATE TABLE sales.orders AS SELECT * FROM (VALUES
        (1, 'a', 'x', 10), (1, 'a', 'x', 10), (1, 'a', 'y', 10), (2, 'b', 'x', 20),
        (NULL, 'c', 'x', 30), (NULL, 'c', 'x', 30), (3, NULL, 'z', 40)) AS v(pk1, pk2, att1, att2)"""
    )
    connection.execute(
        "CREATE TABLE sales.items AS SELECT * FROM (VALUES (1, 'p'), (2, 'q'), (3, NULL)) AS v(id, name)"
    )
    connection.execute(
        "CREATE TABLE sales.logs AS SELECT * FROM (VALUES ('a', 1), ('a', 1), ('b', 2)) AS v(message, level)"
    )
    connection.close()
    monkeypatch.setattr("data_profiler.app_support.load_dotenv", lambda *args, **kwargs: False)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("duckdburl", str(tmp_path / "db_modeling.duckdb"))
    monkeypatch.setenv("odbc_duckdb", f"Driver=DuckDB Driver;Database={warehouse}")
    return tmp_path, warehouse


def test_simple_checks_page(workspace):
    _, warehouse = workspace
    at = _page("1_Simple_checks.py").run()
    at.text_input[0].input("sales.orders").run()
    at.text_input[1].input("pk1, pk2").run()
    at.selectbox[0].select("duckdb").run()
    _no_exceptions(at)
    rows = duckdb.connect(str(warehouse), read_only=True).execute(at.code[0].value).fetchall()
    assert rows == [("Total rows", 7), ("Unique rows", 5), ("a given pks", 4)]


def test_simple_checks_asks_for_key(workspace):
    at = _page("1_Simple_checks.py").run()
    at.text_input[0].input("sales.orders").run()
    assert not at.code
    assert any("at least one key" in info.value for info in at.info)


def test_model_pages_disabled_until_connected(workspace, monkeypatch):
    monkeypatch.delenv("duckdburl")
    at = _page("2_Data_model.py").run()
    _no_exceptions(at)
    assert any("Connect to a catalog first" in warning.value for warning in at.warning)
    assert not at.button


def test_motherduck_without_token_is_refused(workspace, monkeypatch):
    monkeypatch.delenv("duckdburl")
    monkeypatch.delenv("motherduck_token", raising=False)
    monkeypatch.delenv("MOTHERDUCK_TOKEN", raising=False)
    at = _page("2_Catalog_connection.py").run()
    at.radio[0].set_value("MotherDuck").run()
    _widget(at.button, "Connect").click().run()
    _no_exceptions(at)
    assert any("token is required" in error.value for error in at.error)


def test_local_connection_shows_persist_line(workspace, monkeypatch):
    root, _ = workspace
    monkeypatch.delenv("duckdburl")
    at = _page("2_Catalog_connection.py").run()
    _widget(at.text_input, "File path").input(str(root / "other.duckdb")).run()
    _widget(at.button, "Connect").click().run()
    _no_exceptions(at)
    assert any(f"duckdburl={root / 'other.duckdb'}" in code.value for code in at.code)


@pytest.mark.skipif(not _has_duckdb_odbc(), reason="DuckDB ODBC driver not installed")
def test_cases_2_to_5(workspace):
    root, warehouse = workspace

    at = _page("2_Data_model.py").run()
    _widget(at.text_input, "Model name").input("sales")
    _widget(at.selectbox, "SQL provider").select("duckdb")
    at.button[0].click().run()
    _no_exceptions(at)

    workbook = load_workbook(BytesIO(build_template()))
    sheet = workbook.active
    for table, columns in {
        "sales.orders": ["pk1", "pk2", "att1", "att2"],
        "sales.items": ["id", "name"],
        "sales.logs": ["message", "level"],
        "sales.returns": ["id"],
    }.items():
        for column in columns:
            sheet.append([table, None, None, column])
    buffer = BytesIO()
    workbook.save(buffer)
    catalog = connect(target_from_url(str(root / "db_modeling.duckdb")))
    model_id = catalog.connection.execute(
        "SELECT data_model_id FROM db_modeling.schema_modeling.data_model_name WHERE is_active"
    ).fetchone()[0]
    save_details(catalog, model_id, read_template(buffer.getvalue()).rows, keep_empty=True)
    catalog.close()

    at = _page("2_Data_model.py").run()
    for label in ["sales.orders.pk1", "sales.orders.pk2", "sales.items.id", "sales.returns.id"]:
        at.multiselect[0].select(label)
    at.run()
    _widget(at.selectbox, "Field").select("is_pk").run()
    _widget(at.button, "Apply to selected").click().run()
    _no_exceptions(at)
    assert any("Saved 4 row(s)" in message.value for message in at.success)
    assert _widget(at.selectbox, "Field").options == ["column_description", "column_type", "is_pk"]

    _widget(at.selectbox, "Source column").select("sales.items.id").run()
    assert "sales.items" not in _widget(at.selectbox, "Reference table").options
    _widget(at.selectbox, "Reference table").select("sales.orders").run()
    assert _widget(at.selectbox, "Reference column").options == ["pk1", "pk2", "att1", "att2"]
    _widget(at.selectbox, "Reference column").select("pk1").run()
    _widget(at.button, "Add link").click().run()
    _no_exceptions(at)
    assert any("Linked sales.items.id -> sales.orders.pk1" in message.value for message in at.success)

    _widget(at.selectbox, "Source column").select("sales.items.name").run()
    _widget(at.selectbox, "Reference table").select("sales.orders").run()
    _widget(at.selectbox, "Reference column").select("pk2").run()
    _widget(at.selectbox, "Relationship").select("sales.items -> sales.orders (id -> pk1)").run()
    _widget(at.button, "Add link").click().run()
    _no_exceptions(at)

    catalog = connect(target_from_url(str(root / "db_modeling.duckdb")))
    relations = catalog.table("data_model_relations")
    assert catalog.connection.execute(
        f"SELECT COUNT(DISTINCT relationship_id), COUNT(*) FROM {relations} WHERE is_active"
    ).fetchone() == (1, 2)
    catalog.close()

    removes = [button for button in at.button if button.label == "Remove"]
    removes[1].click().run()
    _no_exceptions(at)
    catalog = connect(target_from_url(str(root / "db_modeling.duckdb")))
    assert catalog.connection.execute(
        f"SELECT is_active, pair_order FROM {relations} ORDER BY pair_order"
    ).fetchall() == [(True, 1), (False, 2)]
    catalog.close()

    for mode in ("not_safe", "safe"):
        at = _page("3_Data_profiling.py").run()
        at.radio[0].set_value(mode).run()
        at.number_input[0].set_value(1).run()
        at.button[0].click().run()
        _no_exceptions(at)
        assert any("sales.logs" in warning.value for warning in at.warning)

        at = _page("4_Query_generated_SQL.py").run()
        at.radio[0].set_value(mode).run()
        at.button[0].click().run()
        _no_exceptions(at)
        summary = [markdown.value for markdown in at.markdown if "succeeded" in markdown.value]
        assert summary == ["**3 succeeded, 1 failed.**"], [error.value for error in at.error]
        assert any("returns" in error.value for error in at.error)

        at = _page("5_Data_profile_analysis.py").run()
        at.radio[0].set_value(mode).run()
        at.button[0].click().run()
        _no_exceptions(at)
        assert any("sales.returns" in warning.value for warning in at.warning)
        _widget(at.button, "Generate variation SQL").click().run()
        _no_exceptions(at)

    for mode in ("not_safe", "safe"):
        report = (
            root
            / "output/sales/conn_env/data_profile_analysis"
            / f"data_profile_report_{mode}.csv"
        )
        with report.open() as handle:
            rows = {row["table"]: row for row in csv.DictReader(handle)}
        assert set(rows) == {"items", "logs", "orders"}
        orders = rows["orders"]
        assert (orders["total_rows"], orders["unique_rows"], orders["pk_uniqueness"]) == ("7", "5", "4")
        assert orders["duplicates"] == "False"
        assert orders["is_valid_pk"] == "False"
        assert orders["pk_tested"] == "pk1, pk2"
        assert orders["pct_nulls_pk"] == "20%"
        assert orders["nulls_pk_con"] == "pk1: 20% | pk2: 20%"
        assert rows["items"]["is_valid_pk"] == "True"
        assert rows["items"]["duplicates"] == "True"
        assert rows["logs"]["pk_tested"] == "" and rows["logs"]["duplicates"] == "False"

    variation = next((root / "output/sales/variations_sql").glob("duckdb_not_safe_*.sql"))
    result = duckdb.connect(str(warehouse), read_only=True).execute(variation.read_text()).fetchall()
    assert sorted(result) == [("sales.orders", "att1", False), ("sales.orders", "att2", True)]


def _relationship_model(root, warehouse):
    """Fact and dimension tables from the pains example, and a model linking fk1, fk2 to pk1, pk2."""
    from data_profiler.catalog.details import DetailRow
    from data_profiler.catalog.models import create_model
    from data_profiler.catalog.relations import add_link

    connection = duckdb.connect(str(warehouse))
    connection.execute("CREATE TABLE sales.fact_table (fk1 INTEGER, fk2 VARCHAR)")
    connection.execute("CREATE TABLE sales.dimension_table (pk1 INTEGER, pk2 VARCHAR)")
    fact = {(1, "01"): 1, (1, "02"): 40, (1, "03"): 1, (1, "04"): 40, (1, "05"): 2, (None, "07"): 1}
    dimension = {(1, "01"): 1, (1, "02"): 1, (1, "03"): 3, (1, "04"): 3, (1, "06"): 1, (None, "07"): 1}
    for table, counts in (("fact_table", fact), ("dimension_table", dimension)):
        for key, count in counts.items():
            connection.executemany(f"INSERT INTO sales.{table} VALUES (?, ?)", [key] * count)
    connection.close()

    catalog = connect(target_from_url(str(root / "db_modeling.duckdb")))
    model = create_model(catalog, "sales", "duckdb")
    rows = [
        DetailRow(table, column, schema_name="sales")
        for table, columns in {"fact_table": ["fk1", "fk2"], "dimension_table": ["pk1", "pk2"]}.items()
        for column in columns
    ]
    save_details(catalog, model.data_model_id, rows)

    def key(table, column):
        return DetailRow(table, column, schema_name="sales").key(model.data_model_id)

    first = add_link(catalog, model.data_model_id, key("fact_table", "fk1"), key("dimension_table", "pk1"))
    add_link(
        catalog,
        model.data_model_id,
        key("fact_table", "fk2"),
        key("dimension_table", "pk2"),
        first.relationship_id,
    )
    catalog.close()


RELATIONSHIP_LABEL = "sales.fact_table(fk1, fk2) -> sales.dimension_table(pk1, pk2)"
PAINS_SUMMARY = [
    ["match", "one to one", "1", "1", "1"],
    ["match", "one to many", "1", "1", "3"],
    ["match", "many to one", "1", "40", "1"],
    ["match", "many to many", "1", "40", "3"],
    ["missing dimension", "", "2", "3", "0"],
    ["unused dimension", "", "2", "0", "2"],
]


def _relationships_report(root):
    path = root / "output/sales/conn_env/relationships_analysis/relationships_report.csv"
    with path.open() as handle:
        rows = list(csv.DictReader(handle))
    assert {row["relationship"] for row in rows} == {RELATIONSHIP_LABEL}
    return [[row[name] for name in ("result", "kind_of_join", "keys", "t1_rows", "t2_rows")] for row in rows]


def test_relationship_pages_without_relationships(workspace):
    from data_profiler.catalog.models import create_model

    root, _ = workspace
    catalog = connect(target_from_url(str(root / "db_modeling.duckdb")))
    create_model(catalog, "sales", "duckdb")
    catalog.close()
    for name in ("3_Relationships.py", "5_Relationships_profile_analysis.py"):
        at = _page(name).run()
        _no_exceptions(at)
        assert any("no relationships yet" in info.value for info in at.info)
    at = _page("4_Query_relationships_SQL.py").run()
    _no_exceptions(at)
    assert any("3. Relationships first" in info.value for info in at.info)


def test_relationship_flow(workspace):
    from data_profiler.execution import run_files
    from data_profiler.relationships import relationship_result_folder, relationship_sql_files

    root, warehouse = workspace
    _relationship_model(root, warehouse)

    at = _page("3_Relationships.py").run()
    _no_exceptions(at)
    assert any(RELATIONSHIP_LABEL in markdown.value for markdown in at.markdown)
    _widget(at.button, "Sync SQL").click().run()
    _no_exceptions(at)
    assert any("Synced 1 file(s)" in message.value for message in at.success)

    at = _page("4_Query_relationships_SQL.py").run()
    _no_exceptions(at)
    files = relationship_sql_files("sales")
    assert at.multiselect[0].value == [path.name for path in files]

    at = _page("5_Relationships_profile_analysis.py").run()
    _no_exceptions(at)
    assert any("Run its SQL in 4. Query generated SQL first" in info.value for info in at.info)

    summary = run_files(files, relationship_result_folder("sales"), lambda: duckdb.connect(str(warehouse), read_only=True))
    assert summary.succeeded == 1 and summary.results[0].rows == 8

    at = _page("5_Relationships_profile_analysis.py").run()
    assert any("one to many means one t1 row meets many t2 rows" in caption.value for caption in at.caption)
    _widget(at.button, "Build report").click().run()
    _no_exceptions(at)
    assert any("Built from 1 CSV file(s)" in message.value for message in at.success)
    assert _relationships_report(root) == PAINS_SUMMARY
    assert any("8 key(s)" in markdown.value for markdown in at.markdown)
    assert len(at.dataframe) == 3


@pytest.mark.skipif(not _has_duckdb_odbc(), reason="DuckDB ODBC driver not installed")
def test_relationship_flow_through_odbc(workspace):
    root, warehouse = workspace
    _relationship_model(root, warehouse)
    _widget(_page("3_Relationships.py").run().button, "Sync SQL").click().run()

    at = _page("4_Query_relationships_SQL.py").run()
    _widget(at.button, "Run").click().run()
    _no_exceptions(at)
    summary = [markdown.value for markdown in at.markdown if "succeeded" in markdown.value]
    assert summary == ["**1 succeeded, 0 failed.**"], [error.value for error in at.error]

    at = _page("5_Relationships_profile_analysis.py").run()
    _widget(at.button, "Build report").click().run()
    _no_exceptions(at)
    assert _relationships_report(root) == PAINS_SUMMARY


def test_model_erd_page(workspace):
    from data_profiler.catalog.details import DetailRow
    from data_profiler.catalog.models import create_model
    from data_profiler.catalog.relations import add_link
    from data_profiler.execution import run_files
    from data_profiler.relationships import relationship_result_folder, relationship_sql_files

    root, warehouse = workspace
    connection = duckdb.connect(str(warehouse))
    connection.execute("CREATE TABLE sales.campaigns AS SELECT * FROM (VALUES (1, 'a'), (2, 'b'), (3, 'c')) AS v(campaign_id, name)")
    connection.execute("CREATE TABLE sales.leads AS SELECT * FROM (VALUES (10, 1), (11, 1), (12, 2)) AS v(lead_id, source_campaign_id)")
    connection.close()

    catalog = connect(target_from_url(str(root / "db_modeling.duckdb")))
    model = create_model(catalog, "crm", "duckdb")
    rows = [
        DetailRow("campaigns", "campaign_id", schema_name="sales", column_type="INTEGER", is_pk=True, column_order=1),
        DetailRow("campaigns", "name", schema_name="sales", column_type="VARCHAR", column_order=2),
        DetailRow("leads", "lead_id", schema_name="sales", column_type="INTEGER", is_pk=True, column_order=1),
        DetailRow("leads", "source_campaign_id", schema_name="sales", column_type="INTEGER", column_order=2),
    ]
    save_details(catalog, model.data_model_id, rows)

    def key(table, column):
        return DetailRow(table, column, schema_name="sales").key(model.data_model_id)

    add_link(catalog, model.data_model_id, key("campaigns", "campaign_id"), key("leads", "source_campaign_id"))
    catalog.close()

    _widget(_page("3_Relationships.py").run().button, "Sync SQL").click().run()
    run_files(relationship_sql_files("crm"), relationship_result_folder("crm"), lambda: duckdb.connect(str(warehouse), read_only=True))

    catalog = connect(target_from_url(str(root / "db_modeling.duckdb")))
    add_link(catalog, model.data_model_id, key("leads", "lead_id"), key("campaigns", "name"))
    catalog.close()

    at = _page("Model_ERD.py").run()
    _no_exceptions(at)
    code = at.code[0].value
    assert "campaigns ||--o{ leads" in code
    assert "fact match 66.67%" in code
    assert 'leads }o..o{ campaigns : "lead_id = name (not profiled)"' in code
    assert "col source_campaign_id FK" in code
    assert "direction LR" in code
    assert "col campaign_id PK" in code
    assert "INTEGER campaign_id" not in code
    assert any("1 relationship(s) not profiled yet" in caption.value for caption in at.caption)
    assert (root / "output/crm/erd/crm_erd.mmd").read_text().rstrip("\n") == code.rstrip("\n")

    _widget(at.toggle, "Keys only").set_value(True).run()
    _no_exceptions(at)
    assert "VARCHAR name" not in at.code[0].value
    assert " name\n" not in at.code[0].value

    home = AppTest.from_file(str(PAGES.parent / "Home.py"), default_timeout=60).run()
    _no_exceptions(home)


def test_top_menu_titles(workspace):
    home = AppTest.from_file(str(PAGES.parent / "Home.py"), default_timeout=60).run()
    _no_exceptions(home)
    text = "\n".join(block.value for block in home.markdown)
    titles = [
        "1. Simple checks",
        "2. Catalog connection",
        "3. Data model",
        "4. Model ERD",
        "3. Data profiling",
    ]
    positions = [text.index(title) for title in titles]
    assert positions == sorted(positions)
    assert "numbered the same way" not in text

    model = _page("2_Data_model.py").run()
    _no_exceptions(model)
    assert model.title[0].value == "3. Data model"
    erd = _page("Model_ERD.py").run()
    _no_exceptions(erd)
    assert erd.title[0].value == "4. Model ERD"


def test_odbc_connections_ui_and_erd_picker(workspace):
    from data_profiler.catalog.details import DetailRow
    from data_profiler.catalog.models import create_model
    from data_profiler.catalog.odbc_connections import add_connection

    root, _ = workspace
    catalog = connect(target_from_url(str(root / "db_modeling.duckdb")))
    model = create_model(catalog, "sales", "duckdb")
    save_details(
        catalog,
        model.data_model_id,
        [DetailRow("orders", "id", schema_name="sales")],
    )
    add_connection(catalog, "warehouse", "duckdb", "MotherDuck")
    catalog.close()

    at = _page("2_Data_model.py").run()
    _no_exceptions(at)
    assert any(exp.label == "ODBC connections" for exp in at.expander)
    assert any(widget.label == "Diagram ODBC connection" for widget in at.selectbox)

    erd = _page("Model_ERD.py").run()
    _no_exceptions(erd)
    assert any(widget.label == "Diagram ODBC connection" for widget in erd.selectbox)
    assert any(
        "No profile results yet for connection" in caption.value for caption in erd.caption
    )

    query = _page("4_Query_generated_SQL.py").run()
    _no_exceptions(query)
    assert any(widget.label == "ODBC connection" for widget in query.selectbox)
    assert any(widget.label == "Timeout (seconds)" for widget in query.number_input)


def test_link_lines_name_both_tables(workspace):
    from data_profiler.catalog.details import DetailRow
    from data_profiler.catalog.models import create_model
    from data_profiler.catalog.relations import add_link

    root, _ = workspace
    catalog = connect(target_from_url(str(root / "db_modeling.duckdb")))
    model = create_model(catalog, "sales", "duckdb")
    rows = [
        DetailRow(table, column, schema_name="sales")
        for table, columns in {
            "campaigns": ["campaign_id"],
            "touchpoint": ["lead_id", "campaign_id"],
            "leads": ["source_campaign_id"],
            "items": ["order_pk1", "order_pk2"],
            "orders": ["pk1", "pk2"],
        }.items()
        for column in columns
    ]
    save_details(catalog, model.data_model_id, rows)

    def key(table, column):
        return DetailRow(table, column, schema_name="sales").key(model.data_model_id)

    source = key("campaigns", "campaign_id")
    for table, column in (
        ("touchpoint", "lead_id"),
        ("touchpoint", "campaign_id"),
        ("leads", "source_campaign_id"),
    ):
        add_link(catalog, model.data_model_id, source, key(table, column))
    first = add_link(catalog, model.data_model_id, key("items", "order_pk1"), key("orders", "pk1"))
    add_link(catalog, model.data_model_id, key("items", "order_pk2"), key("orders", "pk2"), first.relationship_id)
    catalog.close()

    at = _page("2_Data_model.py").run()
    _no_exceptions(at)
    _widget(at.selectbox, "Source column").select("sales.campaigns.campaign_id").run()
    text = "\n".join(block.value for block in at.markdown)
    assert "Links from" not in text
    for target in (
        "sales.touchpoint.lead_id",
        "sales.touchpoint.campaign_id",
        "sales.leads.source_campaign_id",
    ):
        assert f"sales.campaigns.campaign_id → {target}" in text

    _widget(at.selectbox, "Source column").select("sales.items.order_pk1").run()
    text = "\n".join(block.value for block in at.markdown)
    assert text.count("sales.items → sales.orders") == 1
    assert "sales.items.order_pk1 → sales.orders.pk1" in text
    assert "sales.items.order_pk2 → sales.orders.pk2" in text
