# Proposal

## Why

Relationships between tables can now be set on a model, but nothing tells the user whether they actually join. Today that check is done by hand: which fact keys find their dimension, which dimension rows nobody uses, and whether a join multiplies rows. The Relationships sections of pains 3, 4, and 5 ask for the same generate, query, and analyze flow that data profiling has, applied to relationships, so a relation gets a number, such as 99% of fact rows joining one to many.

## What Changes

- **3. Relationships** page (replacing the placeholder): for a selected model, it generates one SQL file per active relationship into `./output/<model_name>/relationships_sql/`. Each query returns one row per key: `joined_keys | result | t1_rows | t2_rows | kind_of_join`. `result` is match, missing dimension, or unused dimension. `kind_of_join` is one to one, one to many, many to one, or many to many for matching keys. Nulls become `null_t1` and `null_t2`, so they never join and are still counted.
- **4. Query generated SQL** page in the Relationships category (replacing the placeholder): it runs those files through the model's ODBC connection and saves one CSV per file in `./output/<model_name>/relationships_odbc/`.
- **5. Relationships profile analysis** page (replacing the placeholder): for each relationship it shows the raw per-key data and a summary grouped by `result` and `kind_of_join`, with the number of keys and the fact and dimension rows, and saves the summary as CSV.
- The SQL is generated in Snowflake and DuckDB, from new files in each language folder.
- The existing data profiling (its SQL, pages, specs, and output folders) is not changed.

## Capabilities

### New Capabilities

- `relationship-sql`: generating the per-key join SQL for each active relationship of a model, file naming, and output folder.
- `relationship-query-execution`: running the relationship SQL through ODBC and saving one CSV per file.
- `relationship-analysis`: the raw per-key view and the summary by result and kind of join, per relationship.

### Modified Capabilities

None. `sql-dialects`, `profile-query-execution`, `data-profile-sql`, and `data-profile-analysis` keep their requirements. The shared rules already cover relationships: the language comes from the model, names are quoted per language, and an unsupported language is refused.

## Impact

- New package `src/data_profiler/relationships/` for generation, execution paths, and analysis.
- New files `relationships.py` in `dialects/snowflake/` and `dialects/duckdb/`, using each folder's existing quoting. The `Dialect` protocol and the existing dialect files are unchanged.
- Reuses `run_with_odbc`, `connection_string`, `model_folder`, and `list_links` as they are.
- `app/pages/3_Relationships.py`, `4_Query_relationships_SQL.py`, and `5_Relationships_profile_analysis.py` replace the placeholders; `app/overview.py` drops "not built yet".
- New tests; `README.md` pages table.
- Depends on the relationships from the `fk-reference-picker` change, which is implemented but not yet archived.
