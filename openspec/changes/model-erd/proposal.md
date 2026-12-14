# Proposal

## Why

A model now holds its tables, columns, keys, and relationships, and the relationship profiling measures how each relationship really joins. There is still no picture of the model. The declared direction of a relationship does not say which side is "one": in the `delinea` model, `mkt_campaigns -> mkt_lead` is declared with campaigns as the source, although campaigns is the "one" side, and the reverse is declared too. One declared relationship (`mkt_campaigns(campaign_id) -> mkt_touchpoint(lead_id)`) matches no key at all. An ERD drawn from the declarations alone would be wrong. The profiling counts give enough to draw it accurately.

## What Changes

- A new **Model ERD** page, its own entry in the menu after 2. Data model. The user selects a model and sees its entity-relationship diagram in Mermaid.
- **Entities** are the model's active tables. **Attributes** are their active columns, with type, name, a `PK` flag from `is_pk`, an `FK` flag, and the description.
- **Relationships** come from the active relationships. Cardinality is **strict**: each end's symbol comes from the profiling counts exactly, and the label shows the share of matching keys (for example `99.08% of keys match`).
- The **FK side is decided by the data**: the side holding many rows per key gets the `FK` flag, whatever direction was declared. Relationships declared both ways on the same columns are drawn once.
- A relationship **not profiled yet** is drawn dashed with "zero or more" on both ends, labeled `not profiled`. One with **no matching key** is drawn dashed, labeled `0% match`, and listed in a warning.
- A **table filter** and a **keys only** toggle for large models. Everything is shown by default.
- **Rendering** loads mermaid.js from a CDN inside `st.iframe`. The page also shows the Mermaid code, offers a `.mmd` download, and saves it to `./output/<model_name>/erd/`. Without internet, the diagram says so and the code still works.

## Capabilities

### New Capabilities

- `model-erd`: the ERD of a selected model, with entities, attributes, key flags, strict data-driven relationships, filters, and export.

### Modified Capabilities

None. The ERD only reads the catalog and the relationship result CSVs. The data model, data profiling, and relationship specs are unchanged.

## Impact

- New module `src/data_profiler/erd/__init__.py` (pure functions: cardinality from raw counts, merging, Mermaid text).
- New page `app/pages/Model_ERD.py`. `app/Home.py` gets one entry, and `app/overview.py` and `README.md` describe it.
- Reuses `list_details`, `list_links`, `model_relationships`, `relationship_result_path`, and `read_raw` as they are. Cardinality uses the raw `t1_rows` and `t2_rows`, not the kind-of-join labels, so it does not depend on the label direction.
- No new Python dependency. The browser needs internet access to `cdn.jsdelivr.net` to draw the diagram.
- New tests in `tests/test_erd.py` and an AppTest.
