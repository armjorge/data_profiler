# Proposal

## Why

Model ERD still filters only by picking full `database.schema.table` paths from a multiselect, which is awkward on large models. Users also need the filtered diagram as SVG or PNG for sharing, not only `.mmd`. On the Data model side, compound filters already support schema/table/column but not database, and the export workbook only emits a combined `table` path—users who fill sheets with separate database/schema/table columns need both shapes.

## What Changes

- On 4. Model ERD, replace (or supplement) the full-path multiselect with the same compound filter rules used on Data model: fields for `database`, `schema`, and `table`, operators starts with / ends with / contains / equals, AND within a group and OR across groups
- Offer downloads of the **currently filtered** diagram as SVG and as PNG (keep existing `.mmd` download)
- Extend Data model / export filters with a `database` field
- Export (and blank template) details sheet includes `database`, `schema`, and `table` as separate columns in addition to the combined `table` path (or an equivalent path column); import accepts either the combined path or the separated columns—user chooses how to fill

## Capabilities

### New Capabilities

- (none)

### Modified Capabilities

- `model-erd`: compound path filters on the ERD page; SVG and PNG download of the filtered diagram
- `data-model-catalog`: `database` in compound filters; export/import details sheet carries separate database/schema/table columns alongside the path form

## Impact

- Streamlit: `app/pages/Model_ERD.py`, `app/pages/2_Data_model.py`
- Library: `src/data_profiler/catalog/filters.py`, `src/data_profiler/catalog/exchange.py`, `src/data_profiler/erd/` (image export helpers / Mermaid HTML)
- Possibly a small dependency for SVG→PNG (e.g. cairosvg, or browser-side canvas export from the iframe)
- Tests: filter field coverage, export header/import round-trip, ERD image download smoke
