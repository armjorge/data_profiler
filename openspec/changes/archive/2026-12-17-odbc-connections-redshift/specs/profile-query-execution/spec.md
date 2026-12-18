# Spec Delta

## ADDED Requirements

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

## MODIFIED Requirements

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
