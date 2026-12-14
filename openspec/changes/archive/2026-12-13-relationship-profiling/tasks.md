# Tasks

## 1. SQL renderers

- [x] 1.1 Add `dialects/duckdb/relationships.py` with `relationship_sql(fact, fact_columns, dimension, dimension_columns, label)`: a `-- relationship:` header, the two key CTEs with `null_t1`/`null_t2`, a `FULL OUTER JOIN` on every key part, `joined_keys`, `result`, `t1_rows`, `t2_rows`, and `kind_of_join`. Verify in `tests/test_relationships.py` by running it in DuckDB on the pains example (8 rows with the expected results and kinds) and on a one-column key.
- [x] 1.2 Add `dialects/snowflake/relationships.py` with the same function, using the Snowflake quoting. Verify with a test that checks bare and quoted names, lower-case quoted aliases, and `CAST(... AS VARCHAR)`.
- [x] 1.3 Verify that the existing dialect files and the `Dialect` protocol are unchanged: their checksums match the ones taken before the change, and the only new files are the two `relationships.py` and the shared `dialects/relationship_shape.py` (the project is untracked in git, so `git diff` cannot show this).

## 2. Relationship SQL generation

- [x] 2.1 Create `src/data_profiler/relationships/__init__.py` with `Relationship`, `model_relationships(links)` (group by `relationship_id`, pairs in `pair_order`, `label` as `fact(cols) -> dimension(cols)`), `relationship_hash`, and `relationship_file_name`. Verify with tests: a two-pair relationship gives one `Relationship` with ordered columns, and the same relationship always gives the same name.
- [x] 2.2 Add `write_relationship_sql(model_name, provider, relationships)`: refuse unsupported providers through `get_dialect`, write one file per relationship to `relationships_sql/`, and remove stale `<provider>_relationship_*.sql` files only. Verify with tests: the files are written, a removed relationship's file is deleted and reported, other providers' files stay, and an empty list writes nothing.
- [x] 2.3 Add `relationship_sql_files(model_name)` and `relationship_result_folder(model_name)`. Verify with a test that only matching files are listed, in sorted order.

## 3. Relationship analysis

- [x] 3.1 Add `relationships/analysis.py` with `read_raw` and `summarize`: group by `result` and `kind_of_join`, with `keys`, `t1_rows`, `t2_rows`, `pct_keys`, `pct_t1_rows`, and the fixed row order. Verify that the pains raw example gives exactly the six-row table in `pains/5-data-profile-analysis.md`, that a relationship without fact rows gives `0%`, and that an empty raw file gives an empty summary.
- [x] 3.2 Add `build_report`, `create_report`, `report_path`, and `load_report`: stack the summaries per relationship with a `relationship` column, list relationships without a CSV as missing, and save `relationships_analysis/relationships_report.csv`. Verify with a test where two relationships exist and only one has a CSV.

## 4. Pages

- [x] 4.1 Replace `app/pages/3_Relationships.py`: model picker, list of relationships, Generate SQL, written and removed files with the SQL in expanders, a "no relationships yet" notice, and a note about key types. Verify with an AppTest on a model with one relationship.
- [x] 4.2 Replace `app/pages/4_Query_relationships_SQL.py` with the profiling query layout, without the mode, using `relationship_sql_files` and `run_with_odbc`. Verify with an AppTest showing the "generate first" notice and the file list.
- [x] 4.3 Replace `app/pages/5_Relationships_profile_analysis.py`: Build report, missing list, saved report, then a relationship picker showing its summary and its raw rows with the row count. Verify with an AppTest using a prepared CSV.
- [x] 4.4 Remove "(not built yet)" for Relationships in `app/overview.py` and describe the three pages in the `README.md` pages table. Verify by reading the Home page.

## 5. Verification

- [x] 5.1 Extend `tests/test_end_to_end.py`: in a DuckDB model with a relationship, generate the SQL, run it with a DuckDB-backed `connect` through `run_files`, build the report, and check the summary counts. Verify with `uv run pytest`, where all tests pass.
- [x] 5.2 Confirm that data profiling is untouched: the checksums taken before the change still match for `profiling/`, `execution/`, `analysis/`, the existing dialect files, the pages 3 to 5 of Data profiling, or `openspec/specs/`.
- [x] 5.3 Check the live app: 3. Relationships, 4. Query generated SQL, and 5. Relationships profile analysis render under the Relationships category and run on a throwaway DuckDB model.

## Workflow follow-up

- Archive `fk-reference-picker` before archiving this change, so its relations spec is in the main specs first.
