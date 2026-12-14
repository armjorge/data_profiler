# Tasks

## 1. ERD module

- [x] 1.1 Create `src/data_profiler/erd/__init__.py` with `Cardinality` and `cardinality(raw)` (zero and many per end from `result`, `t1_rows`, and `t2_rows`; match and total keys). Verify in `tests/test_erd.py`: the campaigns case gives left one/one and right zero/many with 99.08%, one stray duplicate makes the right end many, and no match gives 0 matching keys.
- [x] 1.2 Add `Edge`, `merge_edges(relationships, results)`, and `fk_columns(edge)`. Verify with tests: relationships declared both ways become one edge, the FK goes to `mkt_lead.source_campaign_id` when declared from campaigns, and `not profiled` and `0% match` edges flag the declared source.
- [x] 1.3 Add `render_erd(details, edges, tables=None, keys_only=False)`: entity ids with full-path labels and clash handling, sanitized types and names, `PK`/`FK` flags, cleaned comments, markers, solid or dashed lines, and labels. Verify with tests on exact output for a two-table model, an empty type, `NUMBER(38,0)`, a name with a space, a quote in a description, two tables with the same name in different schemas, keys only, and a table filter that drops an edge.

## 2. Page

- [x] 2.1 Add `app/pages/Model_ERD.py`: model picker, tables multiselect, keys only toggle, height input, `st.iframe` with the escaped Mermaid HTML (CDN mermaid 11, strict security, theme from `st.context.theme`, a fallback message), a `0% match` warning, a not-profiled caption, `st.code`, `st.download_button`, and saving to `output/<model>/erd/<model>_erd.mmd`. Verify with an AppTest on a model with one profiled and one unprofiled relationship: no exception, the code contains `||--o{` and `not profiled`, and the file exists.
- [x] 2.2 Register the page in `app/Home.py` after 2. Data model (`title="Model ERD"`, `url_path="model_erd"`), and describe it in `app/overview.py` and the `README.md` pages table. Verify with an AppTest of the Home page, where no exception is raised.
- [x] 2.3 Verify with `uv run pytest` that all tests pass, and that the existing pages, specs, and `relationships`/`analysis` modules are unchanged by checksum.

## 3. Live check

- [x] 3.1 On a throwaway DuckDB catalog and warehouse, open Model ERD in the browser. Check that the diagram renders, that keys only and the table filter work, and that a screenshot shows `||--o{` between the fact and dimension entities.

## Workflow follow-up

- `kind-of-join-direction` is complete and can be archived independently of this change.
