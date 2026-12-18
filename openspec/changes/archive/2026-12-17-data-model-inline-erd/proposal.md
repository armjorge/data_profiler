# Proposal

## Why

Users define relationships on the Data model page but must leave for 4. Model ERD to see how tables connect. An inline Mermaid preview of the filtered tables and columns, placed just above the relationship picker, keeps that context in place so links can be filled faster.

## What Changes

- On 3. Data model, render a Mermaid ERD of the currently filtered tables and columns immediately before the Relationships section
- Draw only relationships whose both ends are in the filtered view, using the same Mermaid rendering already used by Model ERD
- Keep the separate 4. Model ERD page as the full-model / profiling-focused diagram

## Capabilities

### New Capabilities

- (none)

### Modified Capabilities

- `data-model-catalog`: inline filtered ERD preview before the relationship picker
- `model-erd`: clarify that the dedicated ERD page remains; the Data model page may embed the same diagram for the filtered subset

## Impact

- Streamlit: `app/pages/2_Data_model.py` (preview block before Relationships)
- Reuse: `src/data_profiler/erd/` (`render_erd`, `merge_edges`, `mermaid_html`, existing cardinality helpers)
- Tests: page-level or unit coverage that the preview diagram is limited to filtered details and visible links
