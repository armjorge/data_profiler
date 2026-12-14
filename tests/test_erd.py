import pandas as pd

from data_profiler.catalog.details import DetailRow
from data_profiler.erd import (
    NO_MATCH,
    NOT_PROFILED,
    PROFILED,
    Cardinality,
    Edge,
    cardinality,
    entity_ids,
    fk_columns,
    merge_edges,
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


def test_both_ways_become_one_edge_with_fk_on_many_side():
    edges = merge_edges([BACKWARD, FORWARD], {"r1": cardinality(_campaigns_raw())})
    assert len(edges) == 1
    assert edges[0].relationship is FORWARD and edges[0].status == PROFILED
    assert fk_columns(edges[0]) == (LEAD, ("source_campaign_id",))


def test_unprofiled_and_no_match_flag_declared_source():
    (unprofiled,) = merge_edges([FORWARD], {})
    assert unprofiled.status == NOT_PROFILED
    assert fk_columns(unprofiled) == (CAMPAIGNS, ("campaign_id",))
    empty = Cardinality(True, False, True, False, 0, 2)
    assert fk_columns(Edge(FALSE_LINK, empty)) == (CAMPAIGNS, ("campaign_id",))


def test_render_two_tables():
    edges = merge_edges([FORWARD, BACKWARD], {"r1": cardinality(_campaigns_raw())})
    assert render_erd(DETAILS, edges) == (
        "erDiagram\n"
        '    mkt_campaigns["CRM.src_data.mkt_campaigns"] {\n'
        "        NUMBER campaign_id PK \"The 'campaign' key\"\n"
        "        VARCHAR name\n"
        "    }\n"
        '    mkt_lead["CRM.src_data.mkt_lead"] {\n'
        "        NUMBER lead_id PK\n"
        "        unknown source_campaign_id FK\n"
        '        VARCHAR first_name "first name"\n'
        "    }\n"
        '    mkt_campaigns ||--o{ mkt_lead : "campaign_id = source_campaign_id (99.08% of keys match)"\n'
    )


def test_render_unprofiled_and_no_match_are_dashed():
    details = DETAILS + [_row(TOUCH, "lead_id", 1, "NUMBER")]
    no_match = Cardinality(True, False, True, False, 0, 35222)
    text = render_erd(details, merge_edges([FORWARD, FALSE_LINK], {"r3": no_match}))
    assert 'mkt_campaigns }o..o{ mkt_lead : "campaign_id = source_campaign_id (not profiled)"' in text
    assert 'mkt_campaigns }o..o{ mkt_touchpoint : "campaign_id = lead_id (0% match)"' in text
    assert "NUMBER campaign_id PK, FK" in text


def test_keys_only_and_table_filter():
    edges = merge_edges([FORWARD], {"r1": cardinality(_campaigns_raw())})
    keys = render_erd(DETAILS, edges, keys_only=True)
    assert "name" not in keys.replace("first_name", "") and "first_name" not in keys
    assert "unknown source_campaign_id FK" in keys
    filtered = render_erd(DETAILS, edges, tables={CAMPAIGNS.full_path})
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
