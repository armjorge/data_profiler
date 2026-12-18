# Proposal

## Why

Models often need several ODBC endpoints for the same provider (dev/prod accounts). Today one `odbc_<provider>` env value is shared, results are not scoped per connection, Redshift cannot generate SQL, and long-running statements have no timeout.

## What Changes

- Catalog table for named ODBC connections linked to a `sql_provider`, with UI to add/edit/deactivate and discover installed drivers/DSNs
- Query pages pick a connection; CSVs land under per-connection output folders; pending detection is per connection
- Configurable per-file query timeout (default 15 minutes); timeout skips to the next file
- Model ERD / Data model preview: small control to choose which connection’s results feed the diagram
- **Redshift** dialect registered for SQL generation (PostgreSQL-compatible quoting)
- Legacy single-env `odbc_<provider>` remains as fallback when no catalog connection is selected

## Capabilities

### New Capabilities

- (none)

### Modified Capabilities

- `data-model-catalog`: ODBC connection registry in the catalog
- `profile-query-execution`: per-connection runs, folders, timeout
- `relationship-query-execution`: same for relationship SQL
- `model-erd`: diagram connection picker for metrics/edges
- `sql-dialects`: Redshift generates SQL

## Impact

- Catalog schema + `src/data_profiler/catalog/` modules; execution paths; analysis/ERD loaders; query and ERD pages
- New `src/data_profiler/dialects/redshift/`
- Driver/DSN discovery helpers (unix `odbc*.ini`, Windows/`pyodbc.drivers()`)
- Tests for connections, folders, timeout, Redshift
