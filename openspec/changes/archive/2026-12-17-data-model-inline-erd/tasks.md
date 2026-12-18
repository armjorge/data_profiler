# Tasks

## 1. Inline ERD on Data model

- [x] 1.1 Add an ERD preview block on `2_Data_model.py` immediately before Relationships: filtered `visible` details, edges from active links with optional relationship CSV cardinalities, `render_erd` + `mermaid_html` in an iframe, keys-only toggle and height control; verify empty filter shows a message and no diagram
- [x] 1.2 Ensure a relationship with one end outside the filter is omitted and a link between two visible tables appears after add + rerun; verify with a focused unit or page-helper test that `render_erd` for the filtered set matches those rules
- [x] 1.3 Confirm 4. Model ERD still loads unchanged and that the preview does not call `save_erd`; verify manually or with a smoke check that both pages remain available
