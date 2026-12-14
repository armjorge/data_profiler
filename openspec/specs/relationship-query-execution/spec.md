# relationship-query-execution Specification

## Purpose

Runs the relationship SQL through the model's ODBC connection and keeps each result as a CSV, the same way data-profile SQL is run.

## Requirements

### Requirement: Run relationship SQL files
In the Relationships category, the 4. Query generated SQL view SHALL list the relationship SQL files of the selected model and SHALL let the user run all of them or a chosen subset, through the ODBC connection configured for the model's provider.

#### Scenario: Run all files
- **WHEN** the model has three relationship SQL files and the user runs them
- **THEN** the three files are executed through the provider's ODBC connection

#### Scenario: No files yet
- **WHEN** the model has no relationship SQL files
- **THEN** the view says to generate them in 3. Relationships first

### Requirement: One CSV per relationship file
Each executed file SHALL produce one CSV in `./output/<model_name>/relationships_odbc/` with the same base name as the SQL file, a header row, and the raw `joined_keys`, `result`, `t1_rows`, `t2_rows`, and `kind_of_join` rows.

#### Scenario: Successful file
- **WHEN** `duckdb_relationship_ab12cd34ef56.sql` runs without error
- **THEN** `relationships_odbc/duckdb_relationship_ab12cd34ef56.csv` holds its rows

### Requirement: Failures, progress, and secrets
A failing file SHALL write no CSV, SHALL be reported with its error, and SHALL NOT stop the remaining files. The view SHALL show progress and, at the end, the files that succeeded and failed with their duration. ODBC passwords and tokens SHALL NOT be shown or written.

#### Scenario: Missing table
- **WHEN** one relationship's dimension table does not exist in the warehouse
- **THEN** that file is reported as failed with no CSV, and the other files still run
