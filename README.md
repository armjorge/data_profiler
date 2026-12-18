# data_profiler

A data model is only useful once someone has checked it. For every table, the modeler has to look for duplicate rows and confirm the primary key is unique. For every relationship, they have to see whether keys match, which side is missing rows, and whether one row meets many. The reports are always the same. The query files are not: each table and each relationship is another file, and a real model produces a large set of them. Writing, adapting, and re-running that SQL by hand is the work this project takes off the modeler.

The point is a lighter way to model. Keep filling the model while it is still incomplete. See it as a diagram. Take the generated queries and run them directly in the warehouse, without this app. The app can run them and show the same reports, but the queries belong to the modeler either way.

## What you do

**Check one table.** Give a table and its keys. You get SQL for total rows, unique rows, and distinct keys. Copy it and run it where you already work.

**Keep filling the model.** Name a model, then add tables and columns from a spreadsheet or in the app. Mark primary keys and link columns into relationships as you learn them. You do not wait for a finished design before the checks are worth running. Changes are kept as history.

**See the model.** The diagram shows the tables, the keys, and how each relationship actually behaves once the checks have run: one side or many, and whether every key finds a match. Filter large models, switch layout and theme, and export SVG or PNG from the diagram toolbar.

**Get the same reports for the whole model.** One step writes the query files for duplicates, primary-key uniqueness, nulls in keys, and each relationship. There are many files. The reports stay the ones above. Run the SQL yourself in Snowflake, DuckDB, or Redshift, or run it from the app and read the summary.

**Use more than one warehouse login.** On the Data model page, name ODBC connections for the model’s provider (DSN or connection string). Query pages and the ERD each pick which connection’s results to use. Results are stored per connection; a long-running file times out and the run continues with the next.

## Start

Requires [uv](https://docs.astral.sh/uv/) and Python 3.11 or later.

```bash
uv sync
cp .env.example .env
uv run streamlit run app/Home.py
```

The catalog of models lives in DuckDB, local or on MotherDuck. Set `duckdburl` in `.env` (`./db_modeling.duckdb` or `md:db_modeling`). A MotherDuck URL also needs `motherduck_token`. Leave `duckdburl` empty to choose the catalog in the app for that session.

To run the generated SQL from the app, either add named ODBC connections in the Data model page or set an env fallback: `odbc_snowflake`, `odbc_duckdb`, or `odbc_redshift` to a DSN or a connection string. Optional: `odbc_query_timeout_seconds` (default 900). Install that warehouse’s ODBC driver. On macOS that is `brew install unixodbc` plus the Snowflake, DuckDB, or Redshift driver. Skip this if you prefer to run the query files yourself.
