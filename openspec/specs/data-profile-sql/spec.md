# data-profile-sql Specification

## Purpose

Turns the active model into entity-integrity SQL for every table, in the model's language, with a full mode and a lighter safe mode for tables too large for a full distinct.

## Requirements

### Requirement: Generate from the Data profiling view
The Data profiling view SHALL let the user select a model, choose safe or not safe mode, and generate the data-profile SQL for every active table of that model.

#### Scenario: Generate not safe
- **WHEN** the user selects model `sales`, chooses not safe, and generates
- **THEN** SQL files for every active table of `sales` are written in not safe mode

### Requirement: Metrics per table
For each table the SQL SHALL return `total_rows`, `unique_rows` (distinct full rows), `pk_uniqueness` (distinct combinations of the active key columns), and `nulls_pk` for each key column.

#### Scenario: Table with two keys
- **WHEN** table `orders` has active keys `pk1` and `pk2`
- **THEN** its result has `total_rows`, `unique_rows`, `pk_uniqueness`, a `nulls_pk` for `pk1`, and a `nulls_pk` for `pk2`

### Requirement: Null count is per distinct row
`nulls_pk` for a key column SHALL count the distinct full rows in which that column is null, so it shares a base with `unique_rows`.

#### Scenario: Repeated row with a null key
- **WHEN** the same full row, with `pk1` null, appears three times
- **THEN** it adds 1 to `nulls_pk` for `pk1`

### Requirement: Uniform result shape
Every data-profile statement SHALL return the columns `db`, `schema`, `table`, `mode`, `metric_name`, `column_name`, and `metric_value`, one row per metric. `column_name` SHALL be empty except for `nulls_pk`.

#### Scenario: Result rows
- **WHEN** a statement for `orders` with one key runs
- **THEN** it returns four rows in that shape, and only the `nulls_pk` row has a `column_name`

### Requirement: Not safe mode is exact
Not safe mode SHALL compute every metric with exact distinct counts over the table, including a distinct over every column for `unique_rows`.

#### Scenario: Exact unique rows
- **WHEN** a table has 10 rows of which 2 are exact copies of another row
- **THEN** not safe mode returns `unique_rows` 8

### Requirement: Safe mode avoids full-row distincts
Safe mode SHALL NOT run a distinct over all columns. It SHALL compare a hash of each row or key instead, read each table once, and return the same metrics in the same shape.

#### Scenario: Large table
- **WHEN** safe mode is generated for a table
- **THEN** its SQL contains no `SELECT DISTINCT *` and returns the same metric names as not safe mode

#### Scenario: Agreement on a small table
- **WHEN** both modes run on the same small table
- **THEN** they return the same values for every metric

### Requirement: Tables without keys still get row counts
A table with no active key column SHALL still get `total_rows` and `unique_rows`. Its key metrics SHALL be absent, and the view SHALL list it as having no key.

#### Scenario: Table without keys
- **WHEN** table `logs` has no active key
- **THEN** its result has only `total_rows` and `unique_rows`, and the view lists `logs` as without key

### Requirement: Files are batched
The system SHALL group tables into batches and write one SQL file per batch. Batch size SHALL default to 10 tables and SHALL be changeable in the view.

#### Scenario: 25 tables
- **WHEN** a model with 25 tables is generated with the default batch size
- **THEN** three SQL files are written, holding 10, 10, and 5 tables

### Requirement: Output folder
Data-profile SQL SHALL be written to `./output/<model_name>/data_profile_sql/`.

#### Scenario: Output location
- **WHEN** SQL is generated for model `sales`
- **THEN** the files are in `./output/sales/data_profile_sql/`

### Requirement: File names derive from provider, mode, and keys
Each file SHALL be named `<provider>_<mode>_<hash>.sql`. The hash SHALL derive from the tables in the batch and their sorted key columns, so the same tables and keys always give the same name.

#### Scenario: Regenerate without changes
- **WHEN** the same model is generated twice in the same mode without changes
- **THEN** the second run writes the same file names, replacing the files instead of adding new ones

#### Scenario: Key changed
- **WHEN** a key column of a table in a batch changes
- **THEN** that batch gets a new file name

### Requirement: Stale files are removed
After a generation, the folder SHALL hold only the files of that run for the same provider and mode. Files of the other mode SHALL stay.

#### Scenario: Old key file
- **WHEN** a key changed and the model is generated again in safe mode
- **THEN** the safe file with the old name is removed and the not safe files stay

### Requirement: Sync keeps current profile SQL only
When the user syncs or regenerates data-profile SQL for a model and mode, the system SHALL write the SQL files for the model's current active tables and SHALL delete any older profile SQL files of that same provider and mode that no longer match the current batches. Files that still match the current model SHALL remain.

#### Scenario: Table removed from the model
- **WHEN** table `returns` leaves the model and the user syncs safe mode
- **THEN** any safe SQL file that existed only for batches that included `returns` is deleted, and the remaining safe files cover only the tables still active

#### Scenario: Unchanged model
- **WHEN** the user syncs the same model and mode twice with no table or key changes
- **THEN** the folder still holds the same current file names for that provider and mode, and no extra stale files remain
