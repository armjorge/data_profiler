# Spec Delta

## ADDED Requirements

### Requirement: ODBC connection registry
The catalog SHALL store named ODBC connections with a label, `sql_provider`, and a DSN name or connection string. The user SHALL be able to add, update, and deactivate connections. Active connections SHALL be listable filtered by provider. Secrets in connection strings SHALL NOT be shown in clear text in the UI.

#### Scenario: Add Snowflake connection
- **WHEN** the user adds connection `prod` with provider `snowflake` and DSN `SnowflakeProd`
- **THEN** an active catalog row exists for that label and provider

#### Scenario: List by provider
- **WHEN** the model provider is `duckdb` and both Snowflake and DuckDB connections exist
- **THEN** DuckDB query and ERD pickers only offer the DuckDB connections

### Requirement: Discover installed ODBC drivers and DSNs
When creating or editing a connection, the app SHALL offer names discovered from the host: on Linux/macOS from ODBC ini files (`odbcinst.ini` / `odbc.ini`), and on Windows from the installed 64-bit ODBC drivers (and DSNs when available). The user SHALL still save an explicit catalog row; discovery SHALL NOT silently bind a driver to a provider.

#### Scenario: macOS driver list
- **WHEN** `~/.odbcinst.ini` defines `Snowflake ODBC`
- **THEN** that name appears among discoverable drivers for the connection form
