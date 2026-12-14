# pk-variation-sql Specification

## Purpose

For tables whose key is not valid, generates the SQL that shows which non-key columns take more than one value within the same key.

## Requirements

### Requirement: Only tables with an invalid key
The system SHALL generate variation SQL only for tables whose `is_valid_pk` is false in the selected model's report for the chosen mode.

#### Scenario: Mixed report
- **WHEN** the report has 10 tables and 3 have `is_valid_pk` false
- **THEN** variation SQL covers exactly those 3 tables

#### Scenario: Every key valid
- **WHEN** no table in the report has `is_valid_pk` false
- **THEN** no file is written and the app says every key is valid

#### Scenario: No report yet
- **WHEN** the report for the chosen mode does not exist
- **THEN** no file is written and the app asks to build the report first

### Requirement: Columns tested
For each table, the variation SQL SHALL test every active non-key column of that table in the model and SHALL group by the table's active key columns.

#### Scenario: Two keys and two attributes
- **WHEN** table `orders` has keys `pk1` and `pk2` and non-key columns `att1` and `att2`
- **THEN** its SQL groups by `pk1` and `pk2` and tests `att1` and `att2`

### Requirement: Per-key constancy, nulls included
For each key group the SQL SHALL check whether a column has exactly one distinct value, counting null as its own value.

#### Scenario: Null and a value in one key
- **WHEN** within one key group `att1` is null in one row and `A` in another
- **THEN** that group counts two distinct values for `att1`

### Requirement: One verdict per column
The SQL SHALL reduce the groups to one verdict per column, true only when the column has one value in every key group, and SHALL return it as `is_variable` with `table_name` and `column_name`, one row per tested column.

#### Scenario: Column constant in every key
- **WHEN** `att1` has a single value in every key group of `orders`
- **THEN** the row for `orders`, `att1` has `is_variable` true

#### Scenario: Column varies in one key
- **WHEN** `att2` has two values in at least one key group of `orders`
- **THEN** the row for `orders`, `att2` has `is_variable` false

### Requirement: Tables combined in one result
The SQL of one file SHALL return the rows of all its tables together, with `table_name` holding the full path of each table.

#### Scenario: Two tables in one file
- **WHEN** a file covers `orders` and `items`
- **THEN** one query returns the rows of both, each labeled with its full table path

### Requirement: Variation output folder and names
Variation SQL SHALL be written to `./output/<model_name>/variations_sql/` in the model's language, batched like the data-profile SQL, and named `<provider>_<mode>_<hash>.sql` from the tables, keys, and tested columns.

#### Scenario: Output location
- **WHEN** variation SQL is generated for model `sales` in safe mode on Snowflake
- **THEN** the files are `./output/sales/variations_sql/snowflake_safe_<hash>.sql`
