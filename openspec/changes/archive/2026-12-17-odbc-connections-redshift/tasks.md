# Tasks

## 1. Catalog ODBC connections

- [x] 1.1 Add `odbc_connection` table in `ensure_schema` plus `catalog/odbc_connections.py` CRUD (list/add/update/deactivate) and verify unit tests cover round-trip
- [x] 1.2 Add driver/DSN discovery helpers and a compact ODBC connections UI on the Data model page; verify discovery returns names from a fixture ini and AppTest shows the section

## 2. Execution paths and timeout

- [x] 2.1 Scope profile and relationship result folders by `connection_id`, extend `connection_string` / `run_with_odbc` to accept a catalog connection with env fallback, and verify pending is per-connection
- [x] 2.2 Add per-file timeout (default 900s, env/UI override) that records failure and continues; verify a unit test with a fake hung execute
- [x] 2.3 Wire connection picker + timeout on both Query generated SQL pages and verify AppTest or unit coverage of the selected connection path

## 3. ERD diagram connection

- [x] 3.1 Add diagram-connection control on Model ERD and Data model preview; load profile/relationship results from that connection’s folders; verify missing-results caption

## 4. Redshift dialect

- [x] 4.1 Implement `dialects/redshift/` (quoting, simple_checks, data_profile, relationships, variations), register in `_DIALECTS`, and verify `get_dialect("redshift")` plus a small SQL smoke test

## 5. Integration

- [x] 5.1 Run focused pytest for catalog, execution, dialects, and ERD path helpers; fix regressions
