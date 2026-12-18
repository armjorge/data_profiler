# Proposal

## Why

Model ERD and the Data model preview pick Mermaid theme only from Streamlit’s app theme, and PNG export always paints a white canvas. Users who want a bright diagram in a dark Streamlit session (or the reverse), or who need SVG/PNG that match the on-screen look, cannot choose.

## What Changes

- Add an explicit **Bright** / **Dark** control on 4. Model ERD (and the Data model ERD preview) so the rendered Mermaid theme follows the user’s choice, not only the Streamlit theme
- Apply that same choice to SVG and PNG downloads so exported images match the displayed diagram (including PNG background)
- Keep existing filter, keys-only, `.mmd`, and SVG/PNG toolbar behavior otherwise unchanged

## Capabilities

### New Capabilities

- (none)

### Modified Capabilities

- `model-erd`: user-selectable Bright/Dark ERD theme for display and for SVG/PNG export

## Impact

- `app/pages/Model_ERD.py` — theme picker wired into `mermaid_html`
- `app/pages/2_Data_model.py` — same theme choice for the inline ERD preview
- `src/data_profiler/erd/__init__.py` — theme-aware iframe styling and PNG canvas background
- `tests/test_erd.py` — cover theme parameter and export background
- Spec delta under `openspec/changes/erd-theme-export/specs/model-erd/`
