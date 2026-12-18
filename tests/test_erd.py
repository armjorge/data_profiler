import pandas as pd

from data_profiler.catalog.details import DetailRow
from data_profiler.erd import (
    NO_MATCH,
    NOT_PROFILED,
    PROFILED,
    Cardinality,
    Edge,
    TableProfileMetrics,
    cardinality,
    entity_ids,
    fk_columns,
    merge_edges,
    metrics_from_report,
    render_erd,
)
from data_profiler.relationships import Relationship
from data_profiler.tables import TableRef

CAMPAIGNS = TableRef("CRM", "src_data", "mkt_campaigns")
LEAD = TableRef("CRM", "src_data", "mkt_lead")
TOUCH = TableRef("CRM", "src_data", "mkt_touchpoint")
FORWARD = Relationship("r1", CAMPAIGNS, ("campaign_id",), LEAD, ("source_campaign_id",))
BACKWARD = Relationship("r2", LEAD, ("source_campaign_id",), CAMPAIGNS, ("campaign_id",))
FALSE_LINK = Relationship("r3", CAMPAIGNS, ("campaign_id",), TOUCH, ("lead_id",))


def _raw(rows):
    return pd.DataFrame(rows, columns=["result", "t1_rows", "t2_rows"])


def _campaigns_raw():
    return _raw([("match", 1, 150)] * 323 + [("missing dimension", 1, 0)] * 3)


def _row(ref, column, order, column_type=None, is_pk=None, description=None):
    return DetailRow(
        ref.table,
        column,
        database_name=ref.database,
        schema_name=ref.schema,
        column_type=column_type,
        is_pk=is_pk,
        column_order=order,
        column_description=description,
    )


DETAILS = [
    _row(CAMPAIGNS, "campaign_id", 1, "NUMBER(38,0)", True, 'The "campaign" key'),
    _row(CAMPAIGNS, "name", 2, "VARCHAR(16777216)"),
    _row(LEAD, "lead_id", 1, "NUMBER(38,0)", True),
    _row(LEAD, "source_campaign_id", 2, None),
    _row(LEAD, "first name", 3, "VARCHAR"),
]


def test_campaigns_cardinality():
    found = cardinality(_campaigns_raw())
    assert (found.left_zero, found.left_many, found.right_zero, found.right_many) == (False, False, True, True)
    assert found.pct_match == "99.08%"


def test_one_stray_duplicate_makes_many():
    found = cardinality(_raw([("match", 1, 1)] * 99 + [("match", 1, 2)]))
    assert found.right_many and not found.left_many
    assert found.pct_match == "100%"


def test_no_match():
    found = cardinality(_raw([("missing dimension", 326, 0), ("unused dimension", 0, 104981)]))
    assert found.match_keys == 0
    assert Edge(FALSE_LINK, found).status == NO_MATCH


def test_both_ways_become_one_edge_with_fk_on_both_join_columns():
    edges = merge_edges([BACKWARD, FORWARD], {"r1": cardinality(_campaigns_raw())})
    assert len(edges) == 1
    assert edges[0].relationship is FORWARD and edges[0].status == PROFILED
    assert fk_columns(edges[0]) == [
        (CAMPAIGNS, ("campaign_id",)),
        (LEAD, ("source_campaign_id",)),
    ]


def test_unprofiled_and_no_match_flag_both_join_columns():
    (unprofiled,) = merge_edges([FORWARD], {})
    assert unprofiled.status == NOT_PROFILED
    assert fk_columns(unprofiled) == [
        (CAMPAIGNS, ("campaign_id",)),
        (LEAD, ("source_campaign_id",)),
    ]
    empty = Cardinality(True, False, True, False, 0, 2)
    assert fk_columns(Edge(FALSE_LINK, empty)) == [
        (CAMPAIGNS, ("campaign_id",)),
        (TOUCH, ("lead_id",)),
    ]


def test_campaigns_row_match_pct():
    found = cardinality(_campaigns_raw())
    assert found.fact_row_match_pct == "99.08%"
    assert found.dimension_row_match_pct == "100%"


def test_render_two_tables():
    edges = merge_edges([FORWARD, BACKWARD], {"r1": cardinality(_campaigns_raw())})
    assert render_erd(DETAILS, edges) == (
        "erDiagram\n"
        "    direction LR\n"
        '    mkt_campaigns["CRM.src_data.mkt_campaigns"] {\n'
        "        col campaign_id PK, FK \"The 'campaign' key\"\n"
        "        col name\n"
        "    }\n"
        '    mkt_lead["CRM.src_data.mkt_lead"] {\n'
        "        col lead_id PK\n"
        "        col source_campaign_id FK\n"
        '        col first_name "first name"\n'
        "    }\n"
        '    mkt_campaigns ||--o{ mkt_lead : "mkt_lead joins mkt_campaigns through '
        'campaign_id = source_campaign_id (fact match 99.08%; dim match 100%)"\n'
    )
    typed = render_erd(DETAILS, edges, show_types=True)
    assert "NUMBER campaign_id PK, FK" in typed
    assert "direction LR" in typed
    assert "direction TB" in render_erd(DETAILS, edges, direction="TB")


def test_render_unprofiled_and_no_match_are_dashed():
    details = DETAILS + [_row(TOUCH, "lead_id", 1, "NUMBER")]
    no_match = Cardinality(True, False, True, False, 0, 35222)
    text = render_erd(details, merge_edges([FORWARD, FALSE_LINK], {"r3": no_match}))
    assert 'mkt_campaigns }o..o{ mkt_lead : "campaign_id = source_campaign_id (not profiled)"' in text
    assert 'mkt_campaigns }o..o{ mkt_touchpoint : "campaign_id = lead_id (0% match)"' in text
    assert "col campaign_id PK, FK" in text
    assert "NUMBER campaign_id PK, FK" in render_erd(
        details, merge_edges([FORWARD, FALSE_LINK], {"r3": no_match}), show_types=True
    )


def test_keys_only_and_table_filter():
    edges = merge_edges([FORWARD], {"r1": cardinality(_campaigns_raw())})
    keys = render_erd(DETAILS, edges, keys_only=True)
    assert "name" not in keys.replace("first_name", "") and "first_name" not in keys
    assert "col source_campaign_id FK" in keys
    filtered = render_erd(DETAILS, edges, tables={CAMPAIGNS.full_path}, show_types=True)
    assert "mkt_lead" not in filtered and "||--o{" not in filtered
    assert "VARCHAR name" in filtered


def test_same_table_name_in_two_schemas():
    first = TableRef("db", "sales", "orders")
    second = TableRef("db", "archive", "orders")
    third = TableRef(None, None, "2024 items")
    assert entity_ids([first, second, third]) == {
        first: "sales_orders",
        second: "archive_orders",
        third: "_2024_items",
    }


def test_mermaid_html_download_toolbar():
    from data_profiler.erd import mermaid_html

    plain = mermaid_html("erDiagram\n")
    assert "download-svg" not in plain
    html = mermaid_html("erDiagram\n", downloads=True, file_stem="sales_erd")
    assert 'id="download-svg"' in html
    assert 'id="download-png"' in html
    assert "sales_erd.svg" in html
    assert "sales_erd.png" in html
    assert 'theme: "default"' in html
    assert 'context.fillStyle = "#ffffff"' in html
    assert "mermaid@12" in html
    assert 'layout: "elk"' in html
    assert "nodeSpacing: 80" in html
    assert "rankSpacing: 60" in html
    # PNG path uses explicit size + data URL (blob Image load often fails on % width SVGs)
    assert "cloneSvgForExport" in html
    assert "data:image/svg+xml;charset=utf-8," in html
    assert "PNG download failed" in html


def test_mermaid_html_theme_bright_and_dark():
    from data_profiler.erd import (
        ERD_THEME_BRIGHT,
        ERD_THEME_DARK,
        mermaid_html,
        mermaid_theme_name,
    )

    assert mermaid_theme_name(ERD_THEME_BRIGHT) == "default"
    assert mermaid_theme_name(ERD_THEME_DARK) == "dark"
    assert mermaid_theme_name("default") == "default"

    bright = mermaid_html("erDiagram\n", ERD_THEME_BRIGHT, downloads=True)
    assert 'theme: "default"' in bright
    assert 'context.fillStyle = "#ffffff"' in bright
    assert "background: #ffffff" in bright

    dark = mermaid_html("erDiagram\n", ERD_THEME_DARK, downloads=True)
    assert 'theme: "dark"' in dark
    assert 'context.fillStyle = "#1e1e1e"' in dark
    assert "background: #1e1e1e" in dark

    dark_alias = mermaid_html("erDiagram\n", "dark", downloads=True)
    assert 'theme: "dark"' in dark_alias
    assert 'context.fillStyle = "#1e1e1e"' in dark_alias


def test_filtered_preview_omits_hidden_end_keeps_visible_link():
    """Inline Data model ERD: only edges with both ends in the filtered tables."""
    orders = TableRef("CRM", "sales", "orders")
    details = DETAILS + [
        _row(orders, "order_id", 1, "NUMBER", True),
        _row(orders, "campaign_id", 2, "NUMBER"),
    ]
    to_orders = Relationship("r4", CAMPAIGNS, ("campaign_id",), orders, ("campaign_id",))
    edges = merge_edges([FORWARD, to_orders], {})
    filtered = [row for row in details if row.ref in {CAMPAIGNS, LEAD}]
    tables = {row.ref.full_path for row in filtered}
    text = render_erd(filtered, edges, tables=tables)
    assert "mkt_campaigns" in text and "mkt_lead" in text
    assert "orders" not in text
    assert "campaign_id = source_campaign_id" in text
    assert "campaign_id = campaign_id" not in text
    only_campaigns = {CAMPAIGNS.full_path}
    alone = render_erd(
        [row for row in details if row.ref == CAMPAIGNS],
        edges,
        tables=only_campaigns,
    )
    assert "mkt_campaigns" in alone
    assert "mkt_lead" not in alone
    assert "campaign_id = source_campaign_id" not in alone


def test_profile_metrics_on_entities():
    frame = pd.DataFrame(
        [
            {
                "db": "CRM",
                "schema": "src_data",
                "table": "mkt_campaigns",
                "total_rows": 100,
                "unique_rows": 80,
                "pct_nulls_pk": "3%",
                "is_valid_pk": True,
            },
            {
                "db": "CRM",
                "schema": "src_data",
                "table": "mkt_lead",
                "total_rows": 50,
                "unique_rows": pd.NA,
                "pct_nulls_pk": "",
                "is_valid_pk": pd.NA,
            },
        ]
    )
    profiles = metrics_from_report(frame)
    assert profiles[CAMPAIGNS.full_path] == TableProfileMetrics("3%", True, True, 80, "20%")
    assert profiles[LEAD.full_path].row_count == 50
    assert profiles[LEAD.full_path].has_duplicates is None
    text = render_erd(DETAILS, [], profiles=profiles)
    block = text[
        text.index('mkt_campaigns["CRM.src_data.mkt_campaigns"]') : text.index(
            'mkt_lead["CRM.src_data.mkt_lead"]'
        )
    ]
    assert "campaign_id PK" in block
    assert "! 3% nulls" in block
    assert "+ valid" in block
    assert "! dup 20%" in block
    assert "metric nulls_pk" not in text
    assert "metric duplicates" not in text
    assert "metric valid_pk" not in text
    assert block.index("campaign_id") < block.index("metric rows")
    assert 'metric rows "80"' in text
    assert 'metric rows "50"' in text
    assert "mkt_touchpoint" not in text
    clean = render_erd(
        DETAILS,
        [],
        profiles={
            LEAD.full_path: TableProfileMetrics(
                pct_nulls_pk="0%",
                is_valid_pk=True,
                has_duplicates=False,
                row_count=50,
                duplicate_pct="0%",
            )
        },
    )
    assert "+ 0% nulls" in clean
    assert "+ valid" in clean
    assert "+ dup 0%" in clean
    assert "metric nulls_pk" not in clean
