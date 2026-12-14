# Design

## Context

The `fk-reference-picker` change stores relationships as pairs of `attribute_pk` values in `data_model_relations`, grouped by `relationship_id`. `list_links(catalog, model_id)` returns the active pairs as `Link(relationship_id, pair_order, source, target)`, where `source` and `target` are `DetailRow`s carrying the table reference and the column name. The menu already has a Relationships category with three placeholder pages.

Data profiling has the same three steps (generate, query, analyze) in `profiling/`, `execution/`, and `analysis/`, with one folder per SQL language under `dialects/`. The user asked to leave that profiling untouched, so this change adds new modules beside it and only calls the existing ones.

The SQL itself was settled with the user and tested in DuckDB against the pains example. It is written down in `pains/3-data-profiling.md`.

## Goals / Non-Goals

**Goals:**
- One query per relationship returning one row per key, with match, missing dimension, or unused dimension, and the kind of join.
- Run through the existing ODBC runner into `relationships_odbc/`.
- Summarize each relationship by result and kind of join, and save a report for the model.

**Non-Goals:**
- No change to data profiling's code, specs, pages, or output folders.
- No safe or not safe mode. The query reads each table once with a `GROUP BY` on the key, with no distinct over full rows.
- No new languages beyond Snowflake and DuckDB.
- No editing of relationships here; that stays in the Data model page.

## Decisions

### A new `relationships` package
`src/data_profiler/relationships/` holds:
- `__init__.py`: `Relationship` (id, fact `TableRef`, fact columns, dimension `TableRef`, dimension columns, and `label`), `model_relationships(links)`, `relationship_hash`, `relationship_file_name`, `write_relationship_sql`, `relationship_sql_files`, and `relationship_result_folder`.
- `analysis.py`: `read_raw`, `summarize`, `build_report`, `report_path`, `create_report`, and `load_report`.

Folders are `RELATIONSHIPS_SQL_DIR = "relationships_sql"`, `RELATIONSHIPS_ODBC_DIR = "relationships_odbc"`, and `RELATIONSHIPS_ANALYSIS_DIR = "relationships_analysis"`, all under `model_folder(model_name)`.

The alternative was a third mode in `profiling` and `execution`. It was rejected because `sql_files` and `result_folder` are tied to the data-profile folders and modes, and changing them would touch profiling.

### SQL renderers in each language folder, outside the `Dialect` protocol
`dialects/snowflake/relationships.py` and `dialects/duckdb/relationships.py` each expose `relationship_sql(fact, fact_columns, dimension, dimension_columns, label) -> str` and use that folder's `qualified_name`, `quote_identifier`, and `quote_alias`. The package keeps a small `{provider: renderer}` map. It calls `get_dialect(provider)` first, so unsupported languages are refused with the existing message.

Adding a method to `Dialect` was rejected because it would change the protocol data profiling depends on.

The shared query lives in a new `dialects/relationship_shape.py`, which takes the folder's quoting functions as arguments. Both languages share the same shape:
- One CTE per side groups by the key parts, each part as `COALESCE(CAST(col AS VARCHAR), 'null_t1' | 'null_t2') AS k<i>`, with `COUNT(*)`.
- A `FULL OUTER JOIN` on every `k<i>`.
- `joined_keys` concatenates `COALESCE(t1.k<i>, t2.k<i>)` with `|| '-' ||`. A one-column key is just `k1`.
- The `CASE` for `result` and `kind_of_join` exactly as in the pains.

The file starts with a `-- relationship: <label>` comment so a reader knows what it checks. `CAST AS VARCHAR`, `||`, and `FULL OUTER JOIN` are valid in both languages.

### One file per relationship, no batching
The pains say "one relationship per query, same naming and batching as above". Each result is a per-key table whose columns do not name the relationship, so stacking several in one file would mix their keys. Each relationship therefore gets its own file. "Same naming" is kept: `<provider>_relationship_<sha12>.sql`. The batch-size input is dropped.

### Hash and mapping results back
The hash is `sha256(provider + "|" + fact.full_path + "|" + fact columns + "|" + dimension.full_path + "|" + dimension columns)[:12]`, with columns in pair order and lower case. The analysis recomputes the file name from the model's current relationships and looks for the same base name in `relationships_odbc/`. No manifest is needed. A relationship whose columns changed has a new name, and its stale CSV is simply not read. Stale SQL removal matches only `^<provider>_relationship_[0-9a-f]+\.sql$` in `relationships_sql/`.

### Execution reuses the runner as is
The Relationships query page lists `relationship_sql_files(model_name)` (sorted files matching the pattern above) and calls `run_with_odbc(files, relationship_result_folder(model_name), provider)`. Connection setup, error handling, progress, and secret masking come from `execution` unchanged.

### Analysis in pandas
`read_raw` reads the CSV with `joined_keys`, `result`, and `kind_of_join` as text and empty `kind_of_join` as `""`, so the grouping keeps the non-matching rows. `summarize` reproduces the pains `GROUP BY result, kind_of_join` with `keys`, `t1_rows`, and `t2_rows`, then adds `pct_keys` and `pct_t1_rows` in the `format_pct` style of `analysis` (reused, not changed). Rows are ordered: match (one to one, one to many, many to one, many to many), then missing dimension, then unused dimension.

The model report stacks the summaries with a leading `relationship` column and is saved to `relationships_analysis/relationships_report.csv`.

### Pages
- `3_Relationships.py`: select a model, list its relationships, Generate SQL, show the written and removed files, and show each file's SQL in an expander.
- `4_Query_relationships_SQL.py`: the same layout as the profiling query page, without the mode.
- `5_Relationships_profile_analysis.py`: a Build report button with a missing list and the saved report; below it, a relationship picker showing that relationship's summary and its raw rows.

## Risks / Trade-offs

- **Different key types across tables.** Casting both sides to text means `1` and `1.0`, or dates printed differently, will not match. → The 3. Relationships page says so, and a high `missing dimension` count is the signal. Per-type casting is left for later.
- **Large raw results.** One row per key can be millions of rows in a CSV and in the app. → `st.dataframe` scrolls virtually. The summary is the main output, and the raw table shows its row count.
- **`joined_keys` separator.** A key value containing `-` can make two keys look the same in `joined_keys`. The join itself uses the separate parts, so counts stay right. It only affects how the key is displayed.
- **`fk-reference-picker` not archived.** This change depends on its relations table. → Archive it before or together with this one.
