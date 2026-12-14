# Design

## Context

The catalog holds, per model, active `DetailRow`s (table, column, `column_type`, `is_pk`, `column_description`, `column_order`) and active relationship pairs. `model_relationships(list_links(...))` groups the pairs into `Relationship(fact, fact_columns, dimension, dimension_columns)`. For each relationship, `relationship_result_path(model, provider, relationship)` points to the raw CSV of case 4. `read_raw` loads it with `t1_rows`, `t2_rows`, and `result` per key.

Streamlit 1.68 has no Mermaid renderer. Its bundled guidance deprecates `components.v1.html()` and points to `st.iframe()`, which accepts an HTML string and runs its scripts. The user chose to load mermaid.js from a CDN and to keep cardinality strict.

## Goals / Non-Goals

**Goals:**
- An accurate ERD per model: cardinality and FK side from the data, declarations only as a fallback.
- Readable on large models (table filter, keys only).
- Portable output: the Mermaid code, a `.mmd` download, and a saved file.

**Non-Goals:**
- No editing of the model from the ERD.
- No tolerance threshold: one stray duplicate makes an end "many".
- No pan or zoom beyond what the iframe gives, and no image export (mermaid.live does that from the `.mmd`).
- No change to the catalog, the relationship SQL, or the analysis.

## Decisions

### A pure module, `data_profiler.erd`
- `Cardinality(left_zero, left_many, right_zero, right_many, match_keys, total_keys)`, built by `cardinality(raw)`:
  - `left_zero`: any `unused dimension` row.
  - `right_zero`: any `missing dimension` row.
  - `left_many`: any `match` row with `t1_rows > 1`.
  - `right_many`: any `match` row with `t2_rows > 1`.
  - `match_keys / total_keys` gives the label's share, through `format_pct`.
- `Edge(relationship, cardinality | None, status)`, with status `profiled`, `not profiled`, or `0% match`.
- `merge_edges(relationships, results)`: relationships whose (fact, fact columns) and (dimension, dimension columns) swap with each other's are one edge. The kept orientation is the first one with a result, else the first by label. Columns compare case-insensitively.
- `fk_columns(edge)`: the t2 columns when `not left_many and right_many`, otherwise the t1 columns. For `not profiled` and `0% match`, the declared source (t1) columns.
- `render_erd(details, edges, tables=None, keys_only=False) -> str`: the `erDiagram` text.

Cardinality reads only `result`, `t1_rows`, and `t2_rows`, never `kind_of_join`, so it is independent of label direction.

### Mermaid text
- **Entity id**: the table name with characters outside `[A-Za-z0-9_]` replaced by `_`. A clash gets the schema, then the database, as a prefix, and finally a counter. Each entity is declared with its full path as the label: `mkt_campaigns["CRM_DATA_ANALYSIS.src_data.mkt_campaigns"] { ... }`.
- **Attribute**: `<type> <name> <keys> "<comment>"`.
  - The type is the text before any `(`, with invalid characters replaced by `_`, and `unknown` when empty.
  - The name is sanitized the same way. When the name changed, the original goes first in the comment.
  - Keys are `PK`, `FK`, or `PK, FK`.
  - In the comment, `"` becomes `'` and whitespace collapses to single spaces.
  - Attributes keep model order (`column_order`).
- **Markers**, written left (t1) then right (t2):
  - Left end: `||` one, `|o` zero or one, `}|` one or more, `}o` zero or more.
  - Right end: `||`, `o|`, `|{`, `o{`.
  - The line is solid (`--`) for profiled edges and dashed (`..`) for `not profiled` and `0% match`. Those two use `}o..o{`.
- **Label**: `"<t1 cols> = <t2 cols> (<pct> of keys match)"`, `"... (not profiled)"`, or `"... (0% match)"`. Columns are joined with `, `.

### Page `app/pages/Model_ERD.py`
- Placed in `Home.py` in the top section after 2. Data model, as `st.Page(..., title="Model ERD", url_path="model_erd")`. It has no number because it serves no single pains case.
- Flow: `require_catalog`, then `select_model`, then load details, relationships, and the existing result CSVs. Then a tables multiselect (all by default), a keys only toggle, a diagram height input (default 700), `st.iframe(html, height=...)`, warnings for `0% match`, a caption counting `not profiled` edges, `st.code(text, language="text")`, and `st.download_button`. The file is saved when its content changed.
- HTML: the Mermaid text goes HTML-escaped inside `<pre class="mermaid">`. A module script imports `https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs` and calls `mermaid.initialize({startOnLoad: false, securityLevel: "strict", theme})` and `mermaid.run()`. A `try/catch` swaps in a "Mermaid could not load; use the code below" message. The theme is `dark` when `st.context.theme.type == "dark"`, else `default`.

The alternatives were `components.v1.html` (deprecated) and a CCv2 inline component, which is more machinery than a one-way render needs. `st.iframe` with an HTML string is the documented replacement.

## Risks / Trade-offs

- **CDN dependency.** The diagram needs internet in the browser. → An explicit fallback message, plus the code and `.mmd` always available. Major version 11 is pinned, so a new major cannot break the syntax.
- **HTML from catalog text.** Descriptions and names are user-entered. → Everything is HTML-escaped into the `<pre>`, and Mermaid runs with `securityLevel: "strict"`. Comments are also cleaned of quotes.
- **Strict reads look harsh.** One duplicate key turns an end into "many". → That is the chosen behavior; the label's share tells how close it is.
- **Large diagrams.** Hundreds of tables render slowly and small. → The table filter, keys only, and the height input.
- **Stale results.** A result CSV from before a relationship's columns changed is not used, because the file name hashes the columns. That edge shows `not profiled` until it is run again.
