# Design

## Context

See proposal.md for motivation. Today `2_Data_model.py` shows every active detail and builds the relation picker from the full model; template import already exists, but export of the live view does not. `Model_ERD.py` draws Mermaid from catalog + relationship CSVs only. `write_profile_sql` / `write_relationship_sql` already delete stale `.sql` files on regenerate; query pages still default the multiselect to every file.

## Goals / Non-Goals

**Goals:**

- Keep filter, export/import, drop-table, and picker rules in testable library helpers; Streamlit wires them
- Reuse analysis CSVs and relationship raw results for ERD annotations; do not re-query the warehouse from the ERD page
- Make pending-vs-all selection a shared execution helper for profile and relationship query pages
- Preserve catalog history (`is_active` deactivate + insert); never hard-delete detail or relation rows

**Non-Goals:**

- New catalog tables or providers
- Changing the inverted `duplicates` flag semantics in the existing analysis report CSV (ERD will compute “has duplicates” as `total_rows != unique_rows` for display)
- Incremental rewrite of only changed SQL batches (full sync of current files + delete stale is enough)
- Changing Mermaid CDN hosting or ERD page menu number

## Decisions

### 1. Filter model: groups of AND rules, OR across groups

- Represent filters as `list[list[Rule]]` where each `Rule` is `(field, operator, value)` and `field ∈ {schema, table, column}`
- Operators: `starts_with`, `ends_with`, `contains`, `equals`; compare lowercased strings; missing schema treated as `""`
- A row matches if any group matches; a group matches if every rule matches
- Alternative considered: single flat AND/OR expression tree. Rejected as heavier UI for the examples the user gave

### 2. Export workbook shape

- Sheet `details`: columns matching the on-screen frame (`table`, `column_name`, editable fields, derived `is_fk`, `reference`)
- Sheet `relationships`: `relationship_id`, `pair_order`, `from_table`, `from_column`, `to_table`, `to_column`
- Export the currently filtered rows and only relationships whose both ends are in that set
- Import accepts this export (and still accepts the blank template for details). User chooses checkboxes: import details / import relationships
- Alternative considered: one sheet with embedded FK columns only. Rejected because multi-pair relationships need an explicit pairs sheet

### 3. Drop table

- Add `deactivate_table(catalog, data_model_id, table_ref)` that deactivates every active detail of that table via the same history path as a column save
- Relationships become inactive through the existing “both attributes must be active” rule; no separate mass-delete of relation rows
- UI: select table (from filtered or full list) + confirm before drop

### 4. Filtered picker

- Pass filtered `details` into `picker_options` (or a thin wrapper). Source multiselect / selectbox built from filtered labels only
- When the filter leaves fewer than two tables, show the existing “add another table” empty state

### 5. ERD profile metrics

- Prefer `data_profile_analysis/data_profile_report_not_safe.csv`, else `..._safe.csv`, keyed by full table path
- Append metrics into the entity attribute comment (or a synthetic first attribute line) so Mermaid stays valid: e.g. `rows 80 | nulls_pk 3% | valid_pk yes | duplicates yes`
- “Has duplicates” for display: `total_rows != unique_rows` when both present
- Tables without a report row: no metrics; caption lists them as not profiled

### 6. Both-side relationship labels

- Extend `Cardinality` (or a sibling summary) with `fact_row_match_pct` and `dimension_row_match_pct` from raw `t1_rows` / `t2_rows` sums
- Label form: `<dimension> joins <fact> through <keys> (fact match X%; dim match Y%)`
- Keep existing cardinality markers (`||--o{`, dashed not-profiled / 0% match)

### 7. SQL sync and pending runs

- Keep current write helpers; surface them as “Sync SQL” on the profiling / relationships generate pages and report `files` + `removed`
- Add `pending_sql_files(sql_paths, result_dir) -> list[Path]`: pending if missing CSV or SQL mtime > CSV mtime
- Query pages: default multiselect = pending; button or toggle “Select all” / “Run all” expands selection to every file
- Do not auto-delete result CSVs on sync; a newer SQL alone marks the file pending so the next run refreshes the CSV

## Risks / Trade-offs

- [Mermaid comment length] → Mitigation: keep metric text short; keys-only mode still drops non-key attributes but keeps entity-level metric line
- [Export/import ambiguity with blank template] → Mitigation: detect sheets by name; relationships import only when that sheet exists and the user opted in
- [Batch hash churn marks many profile files pending after one table change] → Mitigation: accepted; pending default still avoids re-running untouched relationship files and unchanged profile modes
- [Analysis `duplicates` flag is inverted vs English] → Mitigation: ERD computes display from counts; leave analysis CSV contract unchanged in this change

## Migration Plan

- No catalog migration. Existing models keep working; filters default to empty (show all)
- First Sync after upgrade behaves like today’s Generate (rewrite + remove stale)
- Users re-run pending SQL after Sync to refresh ERD metrics and relationship labels

## Open Questions

- None that block implementation; prefer `not_safe` analysis over `safe` when both exist, as stated above
