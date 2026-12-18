# Design

## Context

See proposal.md for motivation. Data model already uses `apply_filters` with fields `schema` / `table` / `column`. Model ERD uses a multiselect of full paths. Export `DETAILS_HEADERS` starts with a single `table` column holding `ref.full_path`. Mermaid renders in an iframe via `mermaid_html`; only `.mmd` is downloadable today.

## Goals / Non-Goals

**Goals:**

- Reuse the same Rule / group AND–OR filter engine on Model ERD for `database`, `schema`, `table`
- Add `database` to Data model filters
- Export/import details with separated path parts plus a combined path column; accept either fill style
- Download the filtered ERD as SVG and PNG without leaving the page

**Non-Goals:**

- Click-to-edit from the diagram
- Changing relationship sheet from/to columns to separated parts in this change
- Replacing Mermaid with another diagram engine

## Decisions

### 1. Shared filter fields

- Extend `FIELDS` to `("database", "schema", "table", "column")`
- `_haystack` maps `database` → `row.database_name or ""`, `table` → bare `table_name` (not full path)
- Model ERD builds the shown table set from `apply_filters(details, groups)` then `{row.ref.full_path for row in visible}`; keep keys-only and height controls
- Remove the full-path multiselect once compound filters work (default empty filter = all tables)

### 2. Export / template column shape

- Details headers become: `database`, `schema`, `table`, `table_path`, then existing detail columns (`column_name`, …)
- `table` = bare table name; `table_path` = `ref.full_path` (what `table` meant before)
- Import resolution order: non-empty `table_path` → else compose via `parse_table_path(table, database, schema)` → else legacy: a lone `table` column treated as path when `database`/`schema`/`table_path` are absent (old workbooks)
- Blank template uses the same headers as export (`build_export([], [])`)

### 3. SVG / PNG from the filtered Mermaid

- Prefer generating images from the same Mermaid source the iframe shows (filtered `render_erd` text)
- Approach: extend the Mermaid iframe (or a small helper page) to expose SVG via `svg` serialization after `mermaid.run`, then:
  - SVG download: serialized SVG bytes
  - PNG download: draw SVG to canvas (browser) or convert server-side
- Prefer **client-side** export buttons inside/alongside the iframe so quality matches what the user sees; Streamlit receives bytes through a custom component pattern or download links produced in the iframe. If that is too heavy, fall back to a Python conversion of Mermaid→SVG (e.g. mermaid-cli / playwright) for the filtered `.mmd` only—document the choice in implementation notes if the lighter path fails.
- Default assumption for tasks: browser-side SVG extract + canvas PNG from the existing iframe, with Streamlit `download_button` fed by session state or a lightweight component. No new heavy dependency unless required.

### 4. Compatibility

- Old exports with only `table` as full path keep importing
- New exports are not byte-identical to old headers (**compatible** via import rules, not format-identical)

## Risks / Trade-offs

- [PNG fidelity / fonts] → Mitigate by exporting the rendered SVG first; PNG is a raster of that SVG
- [Renaming export `table` → bare name] → Mitigate with `table_path` + legacy import path
- [Iframe ↔ Streamlit download plumbing] → Mitigate with a thin bridge; keep `.mmd` as always-available fallback

## Migration Plan

- No catalog schema migration
- Users re-download blank template / re-export to get new headers; old xlsx still imports

## Open Questions

- None blocking; if browser-side PNG proves unreliable in Streamlit iframes, switch to a documented server-side converter in apply
