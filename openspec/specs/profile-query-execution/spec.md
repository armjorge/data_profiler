# profile-query-execution Specification

## Purpose

Runs the generated data-profile SQL against the model's warehouse through ODBC and keeps each result next to the statement that produced it.

## Requirements

### Requirement: Offer to run generated SQL
For a selected model and mode, the system SHALL list the data-profile SQL files of that mode and SHALL let the user run all of them or a chosen subset.

#### Scenario: Run all safe files
- **WHEN** the user selects model `sales`, mode safe, and runs all
- **THEN** every `snowflake_safe_*.sql` file of `sales` is executed

### Requirement: Execution goes through ODBC
The system SHALL execute the SQL through an ODBC connection to the model's provider. The ODBC data source or connection string SHALL come from the `.env` file or the environment, one per provider.

#### Scenario: Snowflake DSN configured
- **WHEN** the Snowflake ODBC setting is present and the model's provider is `snowflake`
- **THEN** the files run through that ODBC connection

#### Scenario: Setting missing
- **WHEN** no ODBC setting exists for the model's provider
- **THEN** nothing runs and the app names the variable to set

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
