# Tasks

## 1. Path filters and export columns

- [x] 1.1 Extend `FIELDS` / `_haystack` with `database` (bare `table` name stays table-only) and verify unit tests for database equals / starts_with and AND–OR groups that mix database and table
- [x] 1.2 Change export/template details headers to `database`, `schema`, `table`, `table_path`, plus existing detail columns; update `build_export` / `read_export` (and legacy lone-`table` path import) and verify round-trip tests for separated-only, `table_path`-only, and old workbook shapes
- [x] 1.3 Wire the Data model filter editor to include `database` and confirm export/import UI still uses the shared builders

## 2. Model ERD filters and image downloads

- [x] 2.1 Replace the Model ERD full-path multiselect with the compound filter editor (`database` / `schema` / `table`), derive shown tables from `apply_filters`, keep keys-only and height, and verify empty filter shows all tables while a narrowing filter omits one-sided relationships
- [x] 2.2 Add SVG and PNG download of the currently filtered Mermaid diagram (same view as the iframe), keep `.mmd` download, and verify a smoke or unit check that filtered keys-only output is what gets exported
- [x] 2.3 Run focused tests for filters, exchange, and ERD; fix regressions from the header rename

## 3. Verification

- [x] 3.1 Manually or via AppTest smoke: Data model filter by database, export headers, Model ERD filter + SVG/PNG buttons present without breaking the dedicated page
