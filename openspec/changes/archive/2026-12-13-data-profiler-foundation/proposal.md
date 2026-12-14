# Proposal

## Why

Users rewrite the same entity-integrity SQL by hand hundreds of times and keep their data models in Excel, so counts, key checks, and their results drift apart. The business cases in `pains/1-simple-checks.md` through `pains/5-data-profile-analysis.md` describe that work; this change turns each one into system behavior, starting with Snowflake and DuckDB as the SQL languages the app can generate.

## What Changes

- Add a Streamlit app with one view per business case, plus a view to choose where the model catalog lives.
- Case 1: compile the simple-checks SQL (total rows, unique rows, distinct given keys) from a table and its keys.
- Case 2: store named data models and their column details in a DuckDB catalog, local or on MotherDuck, with an xlsx template for bulk entry and history kept by `is_active` instead of deletes.
- Case 3: generate data-profile SQL from the active model in safe and not safe modes, in batches, written to `./output/<model_name>/data_profile_sql/` with names derived from a hash of the keys and the provider.
- Case 4: run the generated SQL through ODBC and save one CSV per SQL file to `./output/<model_name>/data_profile_odbc_<safe|not_safe>/`.
- Case 5: build the data-profile report from those CSVs, and generate the column-variation SQL for tables whose key is not valid into `./output/<model_name>/variations_sql/`.
- Keep the SQL for each language in its own folder, one for Snowflake and one for DuckDB, so another language is a new folder rather than edits across the code.
- The model can still record PostgreSQL and Redshift as its provider, but generating SQL for them is refused with a clear message until their folders exist.
- Out of scope: relationships and relationship analysis, which the business cases leave pending.

## Capabilities

### New Capabilities

- `sql-dialects`: which SQL languages can generate code, how a language is chosen from the model, and how an unsupported language is refused.
- `simple-checks`: compile the total-rows, unique-rows, and distinct-key SQL for one table and its keys (case 1).
- `catalog-connection`: choose and persist whether the model catalog is a local DuckDB file or a MotherDuck database (case 2).
- `data-model-catalog`: create named models, import column details from an xlsx template, edit them in bulk or in the app, and keep every change as history (case 2).
- `data-profile-sql`: generate the safe and not safe data-profile SQL from the active model, batched and named by hash, under the model's output folder (case 3).
- `profile-query-execution`: run generated data-profile SQL through ODBC and save each result as a CSV that matches its SQL file (case 4).
- `data-profile-analysis`: build the per-table report with duplicates, key validity, and null shares from the saved results (case 5).
- `pk-variation-sql`: generate, for tables whose key is not valid, the SQL that shows which non-key columns vary within the key (case 5).

### Modified Capabilities

None. The project has no specs yet.

## Impact

- New Python package and Streamlit app in a repository that currently has no code.
- New dependencies: Streamlit, DuckDB, an xlsx reader and writer, pandas, pyodbc, and python-dotenv.
- External systems: a local DuckDB file or a MotherDuck database for the catalog; Snowflake and DuckDB reached through their ODBC drivers for case 4.
- New generated files under `./output/`, which should not be committed.
