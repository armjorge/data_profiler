# relationship-query-execution Specification

## Purpose

Runs the relationship SQL through the model's ODBC connection and keeps each result as a CSV, the same way data-profile SQL is run.

## Requirements

### Requirement: Run relationship SQL files
In the Relationships category, the 4. Query generated SQL view SHALL list the relationship SQL files of the selected model and SHALL let the user run the pending subset by default or every file when Run all is chosen, or a manually chosen subset, through the ODBC connection configured for the model's provider.

#### Scenario: Run all files
- **WHEN** the model has three relationship SQL files and the user runs them
- **THEN** the three files are executed through the provider's ODBC connection

#### Scenario: No files yet
- **WHEN** the model has no relationship SQL files
- **THEN** the view says to generate them in 3. Relationships first

#### Scenario: Default is pending only
- **WHEN** the user opens the view with one pending file and two up-to-date files
- **THEN** only the pending file is selected until the user changes the selection or chooses Run all

### Requirement: Pending relationship SQL by default
A relationship SQL file SHALL count as pending when it has no result CSV with the same base name under `relationships_odbc/`, or when its SQL file is newer than that CSV. The Relationships Query generated SQL view SHALL select the pending files by default and SHALL offer a Run all option that selects every listed relationship SQL file.

#### Scenario: New relationship never run
- **WHEN** `duckdb_relationship_aaa.sql` has no matching CSV
- **THEN** it is pending and is selected by default

#### Scenario: Regenerated after model change
- **WHEN** a relationship SQL file was rewritten after its CSV was saved
- **THEN** it is pending and is selected by default

#### Scenario: Run all relationships
- **WHEN** one of three files is pending and the user chooses Run all
- **THEN** all three files are selected to run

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

### Requirement: Relationship query through a chosen ODBC connection
The Relationships Query generated SQL view SHALL let the user pick an active catalog ODBC connection matching the model provider. Result CSVs SHALL be stored under that connection’s relationships folder. Pending detection SHALL be per connection. The same per-file timeout rules as data-profile query execution SHALL apply.

#### Scenario: Relationship CSV per connection
- **WHEN** the user runs relationship SQL on connection `prod`
- **THEN** the CSV is written under that connection’s `relationships_odbc` folder for the model
