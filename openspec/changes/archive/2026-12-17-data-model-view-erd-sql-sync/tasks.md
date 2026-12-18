# Tasks

## 1. Data model filters and drop table

- [x] 1.1 Add filter helpers (`Rule`, apply groups with AND inside / OR across, case-insensitive operators on schema/table/column) and verify unit tests cover the `pub_` + `_sk` OR `period` example and the empty-filter case
- [x] 1.2 Add `deactivate_table` (history-preserving deactivate of all active columns for one table) and verify tests that the table disappears from active details while other tables stay
- [x] 1.3 Wire compound filters and drop-table UI on `2_Data_model.py`, scoping the grid and relationship picker to filtered details, and verify manually that a filter hides reference tables and drop removes a table from the view

## 2. Export and import

- [x] 2.1 Implement export workbook builder (details sheet matching the view columns; relationships sheet with pair fields) for a filtered or full detail set, and verify tests on filtered vs full export contents
- [x] 2.2 Implement import from export xlsx with details-only, relationships-only, and both modes, rejecting orphan pairs, and verify tests for each mode plus an orphan rejection
- [x] 2.3 Wire export download and import upload + mode checkboxes on `2_Data_model.py`, and verify a round-trip of export → clear filter → import restores visible rows and links

## 3. ERD profile metrics and both-side labels

- [x] 3.1 Load preferred profile analysis report (`not_safe` then `safe`) into ERD entity metrics (nulls %, valid PK, duplicates as `total != unique`, unique-or-total rows) and verify tests for profiled, unique-missing, and not-profiled tables
- [x] 3.2 Compute fact and dimension row match percentages from relationship raw results; update edge labels to “dimension joins fact through keys” with both shares; verify the campaign/orders scenarios from the model-erd delta
- [x] 3.3 Update `Model_ERD.py` to pass analysis metrics into `render_erd` and list not-profiled tables, and verify the page still renders Mermaid and downloads `.mmd`

## 4. SQL sync and pending execution

- [x] 4.1 Confirm profile and relationship write helpers report removed stale files; label generate actions as Sync on `3_Data_profiling.py` and `3_Relationships.py`, and verify sync after removing a table/relationship deletes the old SQL file while keeping current ones
- [x] 4.2 Add shared `pending_sql_files` helper (missing CSV or SQL newer than CSV) with unit tests for never-run, newer-SQL, and up-to-date cases
- [x] 4.3 Update `4_Query_generated_SQL.py` and `4_Query_relationships_SQL.py` to default the multiselect to pending and offer Run all, and verify pending-only default plus Run all selects every file

## 5. Integration check

- [x] 5.1 Run the focused test modules touched above (`tests/test_catalog.py`, `tests/test_erd.py`, `tests/test_profiling.py`, `tests/test_relationships.py`, `tests/test_execution.py`, plus any new filter/export tests) and verify they pass
