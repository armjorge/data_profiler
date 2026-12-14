# data_profiler

A Streamlit app for the business cases in `pains/`: compile integrity checks, keep data models out of Excel, generate entity-integrity SQL, run it, and judge the results. Snowflake and DuckDB (including MotherDuck) can generate SQL.

## Setup

Requires [uv](https://docs.astral.sh/uv/) and Python 3.11 or later.

```bash
uv sync
cp .env.example .env
uv run streamlit run app/Home.py
```

## Settings in `.env`

| Variable | Used by | Value |
|---|---|---|
| `duckdburl` | Catalog | `./db_modeling.duckdb` for a local file, or `md:db_modeling` for MotherDuck. When empty, choose it in **2. Catalog connection** for the session. |
| `motherduck_token` | Catalog | Your MotherDuck token, required when `duckdburl` starts with `md:`. |
| `odbc_snowflake` | Case 4 | A DSN name or a full ODBC connection string for Snowflake. |
| `odbc_duckdb` | Case 4 | A DSN name or a full connection string, for example `Driver=DuckDB Driver;Database=/path/warehouse.duckdb`. |

Case 4 needs the ODBC driver of each warehouse installed (on macOS, `brew install unixodbc` plus the Snowflake or DuckDB driver).

## Pages

| Page | Business case | What it does |
|---|---|---|
| 1. Simple checks | `pains/1-simple-checks.md` | Table and keys in, three-count SQL out to copy or download. |
| 2. Catalog connection | `pains/2-set-a-model.md` | Local DuckDB file or MotherDuck for `db_modeling.schema_modeling`. |
| 3. Data model | `pains/2-set-a-model.md` | Create models, download and import the xlsx template, edit rows, fill in bulk. Set relationships by picking a source column, then a table of the model (not its own), then a column of that table; several pairs can form one relationship. Relationships are stored in `data_model_relations` between `attribute_pk` keys. Changes keep history through `is_active`. |
| 4. Model ERD | — | Mermaid ERD of a model: tables with their columns, types, `PK` and `FK` flags. Relationship ends are strict, from the relationship results (zero when a key is missing on the other side, many when a key repeats); the FK goes on the side with many rows per key. Not profiled and 0% match relationships are dashed. Table filter and keys only. Rendered with mermaid.js from a CDN; code shown, downloadable, and saved to `output/<model>/erd/`. |
| 3. Data profiling | `pains/3-data-profiling.md` | Safe or not safe SQL to `output/<model>/data_profile_sql/`. |
| 4. Query generated SQL | `pains/4-query-generated-sql.md` | Runs those files through ODBC into `output/<model>/data_profile_odbc_<mode>/`. |
| 5. Data profile analysis | `pains/5-data-profile-analysis.md` | Report to `output/<model>/data_profile_analysis/`, variation SQL to `output/<model>/variations_sql/`. |
| 3. Relationships | `pains/3-data-profiling.md`, Relationships | One SQL file per relationship to `output/<model>/relationships_sql/`. Each returns one row per key: `joined_keys`, `result` (match, missing dimension, unused dimension), `t1_rows` (fact), `t2_rows` (dimension), and `kind_of_join`. Null keys count as `null_t1` / `null_t2` and never join. |
| 4. Query generated SQL (Relationships) | `pains/4-query-generated-sql.md`, Relationships analysis | Runs those files through ODBC into `output/<model>/relationships_odbc/`. |
| 5. Relationships profile analysis | `pains/5-data-profile-analysis.md`, Relationships | Per relationship, the raw keys and a summary by result and kind of join with key and row shares. Report to `output/<model>/relationships_analysis/relationships_report.csv`. |

## Code layout

Each SQL language has its own folder with the same files, so a new language is a new folder:

```
src/data_profiler/dialects/
  snowflake/  simple_checks.py  data_profile.py  variations.py  quoting.py
  duckdb/     simple_checks.py  data_profile.py  variations.py  quoting.py
```

`catalog/` holds case 2, `profiling/` case 3 file writing, `execution/` case 4, and `analysis/` case 5.

## Tests

```bash
uv run pytest
```

The end-to-end test in `tests/test_end_to_end.py` runs cases 2 to 5 through the pages and needs the DuckDB ODBC driver; it is skipped without it.

Planning lives in `openspec/`. The change that built this is `openspec/changes/data-profiler-foundation/`.
