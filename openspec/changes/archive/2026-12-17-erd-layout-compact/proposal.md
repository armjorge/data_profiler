# Proposal

## Why

Model ERD diagrams with full column lists render as tall top-to-bottom stacks that are hard to read for hub-and-spoke schemas. Separate `metric` rows for nulls/duplicates/valid PK add more height without tying quality to the key columns users already look at, and column types are always shown even when they clutter the view.

## What Changes

- Add a **layout direction** control (Top–Bottom / Left–Right) on Model ERD and the Data model ERD preview; default Left–Right for better hub layouts
- Improve spacing via Mermaid `er` config (`nodeSpacing`, `rankSpacing`) and move to **Mermaid 12 + ELK** layout for packing
- Add **Show types** (off by default); when off, attributes omit the type token
- **BREAKING (display only):** fold profile quality (`nulls_pk`, `duplicates`, `valid_pk`) into the PK column attribute line(s) instead of separate `metric` rows; keep a single compact `rows` metric when profiled
- SVG/PNG/theme/filters/keys-only behavior otherwise unchanged

## Capabilities

### New Capabilities

- (none)

### Modified Capabilities

- `model-erd`: layout direction and ELK spacing; optional column types; profile quality on PK attributes

## Impact

- `src/data_profiler/erd/__init__.py` — `render_erd` / `_attribute` / metrics attachment; Mermaid CDN version and initialize config
- `app/pages/Model_ERD.py` and `app/pages/2_Data_model.py` — direction and Show types controls
- `tests/test_erd.py` — attribute shape, types off by default, PK-integrated quality, direction in diagram text
- Spec delta under `openspec/changes/erd-layout-compact/specs/model-erd/`
