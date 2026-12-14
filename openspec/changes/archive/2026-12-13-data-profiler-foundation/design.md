# Design

## Context

The repository has no code yet: a Python `.gitignore`, an empty README, and the business cases in `pains/`. The user already reaches MotherDuck from the editor (`md:my_db`). Requirements are in `specs/`; motivation is in `proposal.md`.

Case files in `pains/` are the user's record of intent and are not edited by this change.

## Goals / Non-Goals

**Goals:**

- One place per SQL language holds every statement that language produces, so adding a language means adding a folder.
- The SQL builders are plain functions that return strings, testable without a warehouse.
- The Streamlit views stay thin: they collect inputs, call the builders, and show results.

**Non-Goals:**

- Relationships and relationship analysis.
- PostgreSQL and Redshift SQL builders. The catalog accepts them as providers, and generation refuses them.
- Scheduling or running profiles outside the app.

## Decisions

### Layout: one folder per SQL language

```
src/data_profiler/
  dialects/
    __init__.py          registry: provider -> dialect, refusal for unsupported ones
    base.py              Dialect protocol and shared table/key types
    snowflake/
      __init__.py        SnowflakeDialect
      quoting.py         identifier quoting
      simple_checks.py   case 1
      data_profile.py    case 3, safe and not safe
      variations.py      case 5, column variations
    duckdb/
      __init__.py        DuckDBDialect (also MotherDuck)
      quoting.py
      simple_checks.py
      data_profile.py
      variations.py
  catalog/               case 2: connection, schema, history, xlsx template
  profiling/             case 3: batching, file naming, writing
  execution/             case 4: ODBC runner, CSV writing
  analysis/              case 5: report from CSVs
app/
  Home.py              st.navigation with page titles numbered by case
  overview.py
  pages/
    1_Simple_checks.py
    2_Catalog_connection.py
    2_Data_model.py
    3_Data_profiling.py
    4_Query_generated_SQL.py
    5_Data_profile_analysis.py
tests/
```

Each language folder exposes the same three builders behind the `Dialect` protocol. Everything outside `dialects/` asks the registry for a dialect by the model's `sql_provider` and never writes SQL text itself. Page numbers match the case numbers in `pains/`.

Alternative: one builder with `if provider == ...` branches. Rejected because every new language would touch every builder.

Alternative: Jinja SQL templates per language. Rejected for now: key and column lists, quoting, and unions are easier to get right in Python, and the files would still need a Python layer to pick them.

### Result shape is long, not wide

Each data-profile statement returns `db, schema, table, mode, metric_name, column_name, metric_value`. A batch is a `UNION ALL` of its tables, so a file is one statement and one CSV regardless of how many tables or keys it holds. The analysis pivots the long rows per table.

Alternative: one wide row per table. Rejected because tables have different numbers of keys, so the columns of a union would not line up.

### Not safe mode follows the case 3 SQL

Per table: `COUNT(*)`; `COUNT(*)` over `SELECT DISTINCT *`; `COUNT(*)` over `SELECT DISTINCT <keys>`; and for each key, `COUNT(*) - COUNT(<key>)` over `SELECT DISTINCT *`.

The case 3 sketch counts distinct values of each key. The report in case 5 divides nulls by `unique_rows`, so the null count is taken over the distinct full rows instead, which keeps the base the same.

### Safe mode hashes instead of distinct over every column

One scan per table:

- Snowflake: `COUNT(*)`, `COUNT(DISTINCT HASH(*))`, `COUNT(DISTINCT HASH(<keys>))`, and `COUNT(DISTINCT CASE WHEN <key> IS NULL THEN HASH(*) END)`.
- DuckDB: the same with `hash(t)` over the row alias. Verified on DuckDB 2.0.1: it hashes the whole row, nulls included, and matched the exact counts on a sample table.

The counts are exact distinct counts of 64-bit hashes. They differ from not safe only on a hash collision, which is negligible at warehouse sizes.

Alternative: `APPROX_COUNT_DISTINCT`. Rejected because `is_valid_pk` compares two counts for equality, and two separate estimates almost never match, so every large table would look invalid.

### File names

`<provider>_<mode>_<hash>.sql`, where the hash is the first 12 hex characters of SHA-256 over the provider, mode, and the sorted list of `db.schema.table` with its sorted key columns. Variation files also include the tested columns. Mode is in the name because both modes share `data_profile_sql/`. The CSV of a file keeps the same base name.

Batches are filled in table order of the model after sorting by full path, so the same model always gives the same batches.

### Catalog storage

DuckDB database `db_modeling`, schema `schema_modeling`, tables `data_model_name` and `data_model_details`. Locally the database is the file named in `duckdburl` (default `./db_modeling.duckdb`); on MotherDuck it is `md:db_modeling` with `motherduck_token` in the environment.

Both tables carry `is_active` and `load_date` (`TIMESTAMP` in `America/Mexico_City`, which is GMT-6). Details store `database_name`, `schema_name`, `table_name`. A detail row is identified by `data_model_id` and the full table path and `column_name`; a change deactivates the active row with that identity and inserts the new one in one transaction.

`data_model_id` is a UUID, so local and MotherDuck catalogs never collide.

Details also store `column_order`, kept across history, so keys appear in `pk_tested` in the order the model lists them.

A local catalog file is attached once to a process-wide in-memory DuckDB instance, and each caller gets a cursor. DuckDB refuses to attach the same file twice in one process, so separate connections would fail when two pages or sessions open the catalog.

### xlsx template

Written and read with openpyxl. Headers: `table`, `database`, `schema`, `column_name`, `column_description`, `column_type`, `is_pk`, `is_fk`, `reference_table`, `reference_column`. `table` alone may hold the full path. True and false accept `true/false`, `1/0`, `yes/no`, and `si/no`.

### ODBC

pyodbc with one setting per provider: `odbc_snowflake` and `odbc_duckdb`, each either a DSN name or a full connection string. Files run one at a time on one connection. Each result is written with pandas to CSV.

### Variation SQL

Per table, the three CTEs from case 5 with the table's name as prefix, ending in a `UNION ALL` of the tables in the batch. `COALESCE(CAST(<col> AS VARCHAR), 'null')` so non-text columns can be compared with the `'null'` label. The aggregate is `BOOLAND_AGG` on Snowflake and `bool_and` on DuckDB. `is_variable` keeps the meaning written in case 5: true when the column has one value in every key group.

### Configuration

`.env` loaded with python-dotenv: `duckdburl`, `motherduck_token`, `odbc_snowflake`, `odbc_duckdb`. A `.env.example` lists them without values. `./output/` and `*.duckdb` are added to `.gitignore`.

### Tooling

Python managed with uv, `pyproject.toml` at the root, tests with pytest. SQL builder tests compare generated text and, for DuckDB, run the SQL on in-memory sample tables.

## Risks / Trade-offs

- [Snowflake SQL cannot be run in tests without an account] -> Snowflake builders are tested on generated text, and each statement is checked once by hand against a Snowflake account before archive.
- [A table in the model may not exist or may have columns the model lacks] -> `DISTINCT *` and row hashes use the real columns; a missing table fails only its file in case 4, which reports it and continues.
- [`is_variable` true means constant, which reads backwards] -> kept as written in case 5; the view labels it "same value in every key".
- [`duplicates` true means no repeated rows, which also reads backwards] -> kept as written in case 5; the view adds a tooltip with the rule.
- [Large batches can still time out] -> batch size is adjustable in the view and each file is run separately.

## Migration Plan

New project, nothing to migrate. Users move their spreadsheets in through the xlsx template.

## Open Questions

- Default batch size of 10 tables may need tuning after the first real run.
