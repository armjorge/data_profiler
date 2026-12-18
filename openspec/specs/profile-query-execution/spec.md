# profile-query-execution Specification

## Purpose

Runs the generated data-profile SQL against the model's warehouse through ODBC and keeps each result next to the statement that produced it.

## Requirements

### Requirement: Offer to run generated SQL
For a selected model and mode, the system SHALL list the data-profile SQL files of that mode and SHALL let the user run the pending subset by default or every file when Run all is chosen, or a manually chosen subset.

#### Scenario: Run all safe files
- **WHEN** the user selects model `sales`, mode safe, and runs all
- **THEN** every `snowflake_safe_*.sql` file of `sales` is executed

#### Scenario: Default is pending only
- **WHEN** the user opens the view with two pending files and one up-to-date file
- **THEN** only the two pending files are selected until the user changes the selection or chooses Run all

### Requirement: Pending profile SQL by default
A data-profile SQL file SHALL count as pending when it has no result CSV with the same base name, or when its SQL file is newer than that CSV. The Query generated SQL view SHALL select the pending files by default and SHALL offer a Run all option that selects every listed file of the mode.

#### Scenario: New file never run
- **WHEN** `snowflake_safe_aaa.sql` has no matching CSV
- **THEN** it is pending and is selected by default

#### Scenario: SQL newer than CSV
- **WHEN** `snowflake_safe_bbb.sql` was rewritten after its CSV was saved
- **THEN** it is pending and is selected by default

#### Scenario: Run all
- **WHEN** two of three files are pending and the user chooses Run all
- **THEN** all three files are selected to run

### Requirement: Execution goes through ODBC
The system SHALL execute the SQL through an ODBC connection to the model's provider. The ODBC data source or connection string SHALL come from the chosen catalog ODBC connection when one is selected, otherwise from the `.env` file or the environment, one per provider (`odbc_<provider>`).

#### Scenario: Snowflake DSN configured
- **WHEN** the Snowflake ODBC setting is present and the model's provider is `snowflake` and no catalog connection is selected
- **THEN** the files run through that ODBC connection

#### Scenario: Setting missing
- **WHEN** no ODBC setting exists for the model's provider and no catalog connection is selected
- **THEN** the view explains how to set it and runs nothing

#### Scenario: Catalog connection preferred
- **WHEN** the user selects catalog connection `prod` for a Snowflake model
- **THEN** the files run through that connection’s DSN or string

#### Scenario: Env fallback
- **WHEN** no catalog connection is selected and `odbc_snowflake` is set
- **THEN** the files run through that ODBC setting

### Requirement: Results are saved as CSV per SQL file
Each executed file SHALL produce one CSV in `./output/<model_name>/data_profile_odbc_<safe|not_safe>/` with the same base name as the SQL file. The CSV SHALL keep the result columns and a header row.

#### Scenario: One file run
- **WHEN** `snowflake_not_safe_ab12cd34ef56.sql` runs successfully
- **THEN** `./output/sales/data_profile_odbc_not_safe/snowflake_not_safe_ab12cd34ef56.csv` holds its result

### Requirement: Failures do not stop the run
When one file fails, the system SHALL write no CSV for it, SHALL report the file and the error, and SHALL continue with the remaining files.

#### Scenario: One of three fails
- **WHEN** the second of three files fails because a table is missing
- **THEN** the first and third CSVs are written and the app reports the second file with the error

### Requirement: Run progress and summary
The system SHALL show progress while files run and, at the end, the number of files that succeeded and failed with each file's duration.

#### Scenario: Summary
- **WHEN** a run of three files finishes with one failure
- **THEN** the app shows 2 succeeded, 1 failed, and the time each file took

### Requirement: Credentials stay out of results
The system SHALL NOT write ODBC passwords or tokens into CSV files, logs under `./output/`, or the screen.

#### Scenario: Error message with connection string
- **WHEN** a connection error includes the connection string
- **THEN** the shown and logged message hides the password and token values

### Requirement: Query through a chosen ODBC connection
The data-profile Query generated SQL view SHALL let the user pick an active catalog ODBC connection whose provider matches the model. Execution SHALL use that connection. Result CSVs SHALL be stored under a folder scoped to that connection. Pending files SHALL be those with no valid CSV for the chosen connection, or whose SQL is newer than that CSV.

#### Scenario: Results per connection
- **WHEN** the user runs a file on connection `prod`
- **THEN** the CSV is written under that connection’s result folder for the model and mode

#### Scenario: Pending is per connection
- **WHEN** connection `dev` already has a CSV but `prod` does not
- **THEN** with `prod` selected the file is pending

### Requirement: Per-file query timeout
Each SQL file run SHALL be subject to a timeout that defaults to 15 minutes and MAY be changed by the user. When a file exceeds the timeout, the run SHALL record a failure for that file, write no CSV for it, and SHALL continue with the remaining files.

#### Scenario: Timeout skips ahead
- **WHEN** a statement exceeds the configured timeout
- **THEN** that file is reported failed with a timeout error and the next selected file still runs
