# Design

## Context

See proposal.md for motivation. `2_Data_model.py` already filters details and scopes the relationship picker. `Model_ERD.py` builds edges from `model_relationships` + result CSVs and calls `render_erd` / `mermaid_html`. The new preview sits on the Data model page just above `st.subheader("Relationships")`.

## Goals / Non-Goals

**Goals:**

- Reuse existing ERD helpers; no second Mermaid pipeline
- Preview follows the same filter as the details grid and picker
- Keep the dedicated Model ERD page unchanged in role

**Non-Goals:**

- Replacing or removing 4. Model ERD
- Editing relationships by clicking the diagram
- Requiring profile analysis metrics on the inline preview (optional if cheap; not required for relationship filling)

## Decisions

### 1. Placement and chrome

- Insert an "ERD preview" block after Fill in bulk and before Relationships
- Default: expanded section with `st.iframe(mermaid_html(...))`, modest height (~400), optional keys-only toggle for denser models
- If `visible` is empty, show info and skip render (same early empty path as today for the rest of the page)

### 2. Diagram inputs

- Details: the filtered `visible` rows (not the full model)
- Edges: `merge_edges(model_relationships(links), cardinalities)` then `render_erd(..., tables=set of visible full paths)` so links with a hidden end drop out via existing table filter behavior
- Cardinalities: load from existing relationship CSVs when present (same as Model ERD); otherwise dashed / not profiled — fine for link-authoring context
- Do not write `save_erd` from the preview (avoid clobbering the dedicated page artifact); optional later

### 3. Shared rendering

- Import `render_erd`, `merge_edges`, `mermaid_html`, `cardinality` from `data_profiler.erd`
- Theme from `st.context.theme` like Model ERD

### Alternative considered

- iframe pointing at Model ERD with query params — rejected; filter state is local to Data model and the user asked for an in-page preview

## Risks / Trade-offs

- [Large filtered sets slow the page] → Mitigation: keys-only toggle; bounded iframe height; filter already limits the set
- [Duplicate Mermaid CDN load vs Model ERD] → Acceptable; pages are separate Streamlit runs

## Migration Plan

- No catalog or file migration. Deploy UI change only.

## Open Questions

- None blocking; keys-only defaults to off so full filtered columns stay visible while linking
