# Tasks

## 1. Analysis

- [x] 1.1 In `src/data_profiler/relationships/analysis.py`, have `read_raw` swap `one to many` and `many to one` in `kind_of_join`, leaving other values unchanged. Verify with a test that a CSV row (1, 150, `many to one`) reads as `one to many` and the file on disk is unchanged.
- [x] 1.2 Update `test_summary_matches_pains` to the new expectation: rows `one to one` (1, 1, 1), `one to many` (1, 1, 3), `many to one` (1, 40, 1), `many to many` (1, 40, 3), missing dimension, and unused dimension, with `pct_t1_rows` 1.18%, 1.18%, 47.06%, 47.06%, 3.53%, 0%. Add the campaigns scenario: 323 keys with `t1_rows` 1 each and 48,467 `t2_rows` summarize as `match` / `one to many`. Verify with `uv run pytest tests/test_relationships.py`.
- [x] 1.3 Leave the SQL tests unchanged. Verify that `test_duckdb_sql_classifies_every_key` still passes with the SQL's original labels.

## 2. Page and end to end

- [x] 2.1 Add the reading-direction sentence to the caption of `app/pages/5_Relationships_profile_analysis.py`. Verify by an AppTest asserting the caption text.
- [x] 2.2 Update `PAINS_SUMMARY` in `tests/test_end_to_end.py` to the new labels and order. Verify with `uv run pytest`, where all tests pass.
- [x] 2.3 Confirm that the SQL, execution, and data profiling files are unchanged, by comparing their checksums before and after.

## Workflow follow-up

- Archive `relationship-profiling` before archiving this change, so the `relationship-analysis` main spec exists for this delta to modify.
- `pains/3-data-profiling.md` and `pains/5-data-profile-analysis.md` still describe the old reading; update them if you want them to match.
