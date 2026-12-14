# 2. Set a model

The target table is `db_modeling.schema_modeling.data_model_details`.

- `table`. Either the full path is split into columns such as database and schema, or the path is part of `table`.
- `column_name`
- `column_description`
- `column_type`
- `is_pk`. True or False.
- `is_fk`. True or False.
- `reference_table`. When `is_fk` is true, this is a valid table.
- `reference_column`. When `is_fk` is true, this is a valid column of that table.
- `data_model_id`
- `is_active`
- `load_date`, GMT-6
- `data_model_id`

First step: create a model and assign a name. Then the user downloads an xlsx template and fills at least `table` and `column_name`. The remaining fields can be filled in the app.

Select the model, display its details, and allow the existing attributes to be filled in bulk or inside the app.

The model header is `db_modeling.schema_modeling.data_model_name`:

- `data_model_id`
- `model_name`
- `sql_provider`. Values: snowflake, duckdb, postgresql, redshift.

When the user changes a field, the old row is not deleted. It is flagged `is_active = false`.

The catalog is generated in a DuckDB database. The user chooses whether that database is local or MotherDuck remote within another app view. If want to persistent connection, ask to add .env or terminal variable setting: duckdburl=
or whatever needed to stablish a dudck db connection. 
