# Tasks

## 1. Project setup

- [x] 1.1 Create `pyproject.toml` with uv (Streamlit, duckdb, pandas, openpyxl, pyodbc, python-dotenv; pytest for dev) and the `src/data_profiler/` and `app/` layout from design.md; verify `uv sync` succeeds and `uv run pytest` runs with no tests
- [x] 1.2 Add `.env.example` with `duckdburl`, `motherduck_token`, `odbc_snowflake`, `odbc_duckdb`, and add `output/`, `*.duckdb`, `.env` to `.gitignore`; verify `git status` shows no `.env` or `output/`
- [x] 1.3 Create `app/Home.py` with one page per business case, numbered as in `pains/`; verify `uv run streamlit run app/Home.py` shows every page in the sidebar

## 2. SQL languages

- [x] 2.1 Add `dialects/base.py` with the `Dialect` protocol and table and key types, and `dialects/__init__.py` with the registry that returns Snowflake or DuckDB and refuses PostgreSQL and Redshift with the supported list; verify with unit tests for both paths
- [x] 2.2 Add identifier quoting in `dialects/snowflake/quoting.py` and `dialects/duckdb/quoting.py`; verify tests with spaces, mixed case, and reserved words such as `order`

## 3. Case 1: simple checks

- [x] 3.1 Implement `simple_checks.py` in both language folders returning the three-row `metric_name`, `metric_value` statement; verify text tests for both, and that the DuckDB statement returns the expected counts on an in-memory sample table
- [x] 3.2 Build `1_Simple_checks.py` with table, keys, language choice, missing-input messages, and copy and download; verify by hand that a downloaded file equals the shown SQL

## 4. Case 2: catalog connection

- [x] 4.1 Implement `catalog/connection.py` reading `duckdburl` and `motherduck_token`, connecting to a local file or MotherDuck, and creating the two catalog tables when missing; verify tests on a temporary local file, including that existing rows are untouched
- [ ] 4.2 Build `2_Catalog_connection.py` with local or MotherDuck choice, the `.env` line to persist it, masked token, and errors that keep the model views disabled; verify by hand with and without a token

## 5. Case 2: data model

- [x] 5.1 Implement model creation and header history (unique active name, UUID id, provider change keeps the id); verify tests
- [x] 5.2 Implement detail save with history (deactivate and insert in one transaction, GMT-6 `load_date`, no-op when unchanged) and the foreign-key check inside the model; verify tests for change, no change, and invalid reference
- [x] 5.3 Implement table path parsing for one `table` value or separate database, schema, and table; verify tests for both forms
- [x] 5.4 Implement xlsx template download and import, rejecting rows without `table` or `column_name` with row numbers; verify a round-trip test with a generated file
- [x] 5.5 Build `2_Data_model.py` with create, select, template, import, row edit, and bulk fill; verify by hand that a bulk `is_pk` change creates history rows

## 6. Case 3: data-profile SQL

- [x] 6.1 Implement not safe and safe `data_profile.py` for DuckDB in the long result shape, including tables without keys; verify both modes return equal metrics on sample tables with repeated rows and null keys
- [x] 6.2 Implement the same for Snowflake with `HASH(*)` in safe mode; verify text tests and that safe mode contains no `SELECT DISTINCT *`
- [x] 6.3 Implement `profiling/` batching, `<provider>_<mode>_<hash>.sql` names, writing to `./output/<model_name>/data_profile_sql/`, and removal of stale files of the same mode; verify tests for 25 tables in 3 files, stable names, and a new name after a key change
- [x] 6.4 Build `3_Data_profiling.py` with model, mode, batch size, unsupported-provider message, and the list of tables without keys; verify by hand on a sample model

## 7. Case 4: query generated SQL

- [x] 7.1 Implement `execution/` ODBC runner reading `odbc_<provider>`, running files one by one, writing CSVs with the same base name to `data_profile_odbc_<mode>/`, continuing after failures, and masking secrets in errors; verify tests with a fake connection, including one failing file
- [x] 7.2 Build `4_Query_generated_SQL.py` with file selection, progress, and the success and failure summary; verify a DuckDB run through its ODBC driver writes the CSVs

## 8. Case 5: data-profile analysis

- [x] 8.1 Implement `analysis/` report: pivot the long rows, `duplicates`, `is_valid_pk`, `pk_tested`, `pct_nulls_pk`, `nulls_pk_con`, empty key columns for tables without keys, and missing tables; verify tests with the scenarios in the `data-profile-analysis` spec
- [x] 8.2 Implement `variations.py` in both language folders and the batching into `./output/<model_name>/variations_sql/` for tables with `is_valid_pk` false; verify the DuckDB statement on a sample table with one constant and one varying column, and Snowflake text tests using `BOOLAND_AGG`
- [x] 8.3 Build `5_Data_profile_analysis.py` showing and saving `data_profile_report_<mode>.csv`, the missing tables, labels for `duplicates` and `is_variable`, and the variation SQL button; verify by hand on the CSVs from task 7.2

## 9. Integration

- [x] 9.1 Run cases 2 to 5 end to end on a local DuckDB model and confirm the report matches hand-counted values; verify `uv run pytest` passes
- [ ] 9.2 Run one safe and one not safe file and one variation file against a Snowflake account through ODBC; verify each returns the expected columns
- [x] 9.3 Document setup, `.env` values, and the page for each case in `README.md`; verify a fresh clone starts the app following it

## Workflow follow-up

- Archive the change with `/openspec-archive-change data-profiler-foundation` after review.
