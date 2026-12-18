# Proposal

## Why

Large models are hard to edit and reason about in the current Data model and ERD pages: there is no compound filter, no round-trip export of the live view, no table-level drop, and the ERD does not show profile metrics or both sides of a join. Generated SQL can already be regenerated, but query pages still default to running everything, which wastes warehouse time after small model edits.

## What Changes

- Add compound schema / table / column filters (AND / OR groups with starts-with, ends-with, contains, equals) on the Data model view
- Scope the relationship picker to the filtered tables and columns
- Export the visible model (details as shown in the view, plus relationships) to xlsx; import details and/or relationships from a prior export
- Let the user drop an entire table from the model (deactivate all of its columns, history-preserving)
- Enrich the ERD with profile metrics per table (`%` nulls in PK, valid PK, duplicates, unique or total rows) and both-side relationship labels (dimension joins fact through keys; fact→dimension and dimension→fact match `%`)
- Treat profile and relationship SQL generation as a sync: rewrite current files, delete stale ones, keep current; query pages default to pending files only, with an explicit Run all option

## Capabilities

### New Capabilities

- (none)

### Modified Capabilities

- `data-model-catalog`: compound filters, filtered relation picker, export / import of details and relationships, drop table with columns
- `model-erd`: table profile metrics on entities; both-side relationship wording and match percentages
- `data-profile-sql`: sync generation removes stale files and keeps current ones after model changes
- `profile-query-execution`: default to pending SQL files; optional Run all
- `relationship-sql`: sync generation removes stale files and keeps current ones after relationship changes
- `relationship-query-execution`: default to pending relationship SQL files; optional Run all

## Impact

- Streamlit pages: `app/pages/2_Data_model.py`, `app/pages/Model_ERD.py`, `app/pages/3_Data_profiling.py`, `app/pages/3_Relationships.py`, `app/pages/4_Query_generated_SQL.py`, `app/pages/4_Query_relationships_SQL.py`
- Library: `src/data_profiler/catalog/` (details, relations, template / export), `src/data_profiler/erd/`, `src/data_profiler/profiling/`, `src/data_profiler/relationships/`, `src/data_profiler/execution/`, `src/data_profiler/analysis/` (read profile reports for ERD)
- Tests under `tests/` for filtering, export/import, drop table, ERD labels, and pending-file selection
- No new providers or catalog schema tables; drop and import continue the existing `is_active` history pattern
