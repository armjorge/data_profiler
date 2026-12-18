# Design

## Context

See proposal.md. Today `connection_string(provider)` reads `odbc_<provider>`; result folders are model-global; Redshift is listed in `PROVIDERS` but missing from `_DIALECTS`.

## Goals / Non-Goals

**Goals:** Catalog ODBC rows; discover drivers/DSNs; per-connection result paths; query + ERD pickers; 15m default timeout; Redshift dialect.

**Non-Goals:** PostgreSQL dialect (except reuse by Redshift); storing passwords in clear UI; running all connections in one click.

## Decisions

### 1. Table `odbc_connection`

Columns: `connection_id` (uuid/text), `label`, `sql_provider`, `dsn_or_conn`, `is_active`, `load_date`. History-style deactivate like other catalog tables. Module `catalog/odbc_connections.py`.

### 2. Result paths

`model_folder / f"conn_{connection_id}" / data_profile_odbc_{mode}` and `.../relationships_odbc`. Env-only runs use `conn_env` or keep legacy folders when no connection_id — prefer `conn_env` for consistency when falling back.

### 3. Timeout

`run_files` accepts `timeout_seconds` (default 900). Use a worker thread + join timeout; on expiry close/cancel best-effort and mark FileResult error `Query timed out after Ns`. UI number input + env `odbc_query_timeout_seconds`.

### 4. Discovery

`execution/odbc_discover.py`: parse ini sections for drivers/DSNs; on Windows use `pyodbc.drivers()`. UI selectbox + free-text override.

### 5. Redshift dialect

Copy DuckDB structure with `"` quoting (same as DuckDB quoting helpers). Register `RedshiftDialect` in `_DIALECTS`.

### 6. Session keys

`query_odbc_connection_id`, `erd_odbc_connection_id` (shared ERD surfaces).

## Risks / Trade-offs

- [Thread timeout may not kill ODBC server-side] → Document; still unblock the UI loop
- [Legacy CSVs outside conn_ folders] → Env fallback reads legacy path if `conn_env` empty for migration convenience

## Migration Plan

- Create table in `ensure_schema`. Existing env DSNs keep working via fallback. Users add catalog rows when they want multi-account.

## Open Questions

- None.
