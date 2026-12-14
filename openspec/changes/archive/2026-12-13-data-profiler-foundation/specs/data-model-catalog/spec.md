# Spec Delta

## Purpose

Replaces the Excel data model with a catalog of named models and their column details, filled from a template or in the app, keeping every change as history.

## ADDED Requirements

### Requirement: Create a named model
The user SHALL create a model by giving a `model_name` and a `sql_provider` of `snowflake`, `duckdb`, `postgresql`, or `redshift`. The system SHALL assign a new `data_model_id` and store it in `db_modeling.schema_modeling.data_model_name`.

#### Scenario: New model
- **WHEN** the user creates model `sales` with provider `snowflake`
- **THEN** `data_model_name` has one active row for `sales` with a new `data_model_id` and provider `snowflake`

#### Scenario: Duplicate active name
- **WHEN** the user creates a model whose name matches an active model
- **THEN** the model is not created and the app says the name is taken

### Requirement: Column detail fields
Each row of `db_modeling.schema_modeling.data_model_details` SHALL hold `data_model_id`, the table location, `column_name`, `column_description`, `column_type`, `is_pk`, `is_fk`, `reference_table`, `reference_column`, `is_active`, and `load_date`.

#### Scenario: Stored row
- **WHEN** a column detail is saved
- **THEN** its row has every field above, with `is_pk` and `is_fk` as true or false

### Requirement: Table location in either form
The system SHALL accept a table location either as separate database, schema, and table values, or as one `table` value holding the full path. It SHALL store database, schema, and table separately.

#### Scenario: Full path in one value
- **WHEN** a row gives `table` as `db1.sch1.orders`
- **THEN** it is stored as database `db1`, schema `sch1`, table `orders`

#### Scenario: Split columns
- **WHEN** a row gives database `db1`, schema `sch1`, and table `orders`
- **THEN** it is stored the same way as the full path

### Requirement: Download the xlsx template
For a selected model, the system SHALL offer an xlsx template whose headers are the editable detail fields. `table` and `column_name` SHALL be marked as required.

#### Scenario: Download template
- **WHEN** the user downloads the template for model `sales`
- **THEN** the file opens in Excel with one header row of the editable fields and no data rows

### Requirement: Import the filled template
The system SHALL import a filled template into the selected model. Rows missing `table` or `column_name` SHALL be rejected and listed with their row numbers. Valid rows SHALL still be imported.

#### Scenario: Minimal rows
- **WHEN** the template has rows with only `table` and `column_name`
- **THEN** those rows are stored as active with the other fields empty and `is_pk` and `is_fk` false

#### Scenario: Row without column name
- **WHEN** row 7 of the template has a table and no column name
- **THEN** row 7 is reported as rejected and the other rows are imported

### Requirement: View and edit a model's details
After selecting a model, the system SHALL show its active details and SHALL let the user edit any field one row at a time in the app.

#### Scenario: Edit one field
- **WHEN** the user marks `order_id` of `orders` as a key and saves
- **THEN** the view shows `order_id` with `is_pk` true

### Requirement: Fill attributes in bulk
The system SHALL let the user select several rows and set one field to one value for all of them in a single save.

#### Scenario: Mark several keys
- **WHEN** the user selects three columns and sets `is_pk` to true
- **THEN** all three show `is_pk` true after one save

### Requirement: Changes keep history
A change SHALL NOT delete or overwrite a row. The system SHALL set the previous row's `is_active` to false and insert the new values as an active row, both stamped with `load_date` in GMT-6.

#### Scenario: Change a description
- **WHEN** the user changes the description of `order_id`
- **THEN** the table holds the old row with `is_active` false and a new row with the new description and `is_active` true

#### Scenario: Save without differences
- **WHEN** the user saves a row whose values did not change
- **THEN** no row is added and no row is deactivated

### Requirement: Model header changes keep history
Changing a model's `model_name` or `sql_provider` SHALL deactivate the previous header row and insert an active one with the same `data_model_id`.

#### Scenario: Change the provider
- **WHEN** the user changes model `sales` from `snowflake` to `duckdb`
- **THEN** `sales` keeps its `data_model_id`, the old header row is inactive, and the active row says `duckdb`

### Requirement: Foreign keys point inside the model
When `is_fk` is true, `reference_table` SHALL name an active table of the same model and `reference_column` SHALL name an active column of that table. Otherwise the row SHALL NOT be saved and the app SHALL say why.

#### Scenario: Missing reference column
- **WHEN** a row has `is_fk` true and `reference_column` names a column that table does not have
- **THEN** the row is not saved and the app names the missing column

### Requirement: Later work reads only active rows
Data-profile SQL, variation SQL, and the analysis SHALL use only active detail rows and the active header of the model.

#### Scenario: Key removed
- **WHEN** a column was a key and its active row now has `is_pk` false
- **THEN** generated SQL does not treat it as a key
