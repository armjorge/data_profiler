# Spec Delta

## ADDED Requirements

### Requirement: Database in compound filters
The Data model compound filter SHALL include `database` as a filterable field alongside `schema`, `table`, and `column`, using the same operators and AND/OR group rules. Matching on `database` SHALL use the detail row's database name and SHALL ignore case. An empty database name SHALL match only rules that target an empty value under the chosen operator.

#### Scenario: Filter by database
- **WHEN** the user adds `database equals CRM` and the model has tables in `CRM` and `OPS`
- **THEN** only columns whose database is `CRM` are visible

#### Scenario: Database with table prefix
- **WHEN** the user adds a group with `database equals CRM` and `table starts with mkt_`
- **THEN** only columns in `CRM` tables starting with `mkt_` are visible

### Requirement: Separated path columns on export and import
The details sheet of the export workbook and the blank template SHALL include separate `database`, `schema`, and `table` columns in addition to a combined path column named `table_path` (the full `database.schema.table` form when parts exist). The on-screen details grid MAY keep showing a single path for editing convenience. Import SHALL accept a row that supplies either `table_path` or the separated `database` / `schema` / `table` fields (or both, with `table_path` winning when present and non-empty). Relationship sheets MAY keep using full paths for from/to tables.

#### Scenario: Export includes separated columns
- **WHEN** the user exports visible details that include `CRM.src_data.mkt_lead`
- **THEN** the details sheet has columns `database`, `schema`, `table`, and `table_path`, with values `CRM`, `src_data`, `mkt_lead`, and `CRM.src_data.mkt_lead`

#### Scenario: Import with separated columns only
- **WHEN** the user imports a row with `database` `CRM`, `schema` `src_data`, `table` `orders`, and empty `table_path`
- **THEN** the row is saved as table path `CRM.src_data.orders`

#### Scenario: Import with combined path
- **WHEN** the user imports a row with `table_path` `CRM.src_data.orders` and blank separated columns
- **THEN** the row is saved as `CRM.src_data.orders`

#### Scenario: Blank template headers
- **WHEN** the user downloads the blank template
- **THEN** the details sheet headers include `database`, `schema`, `table`, `table_path`, and the other detail columns already required for export

## MODIFIED Requirements

### Requirement: Compound filters on the details view
The Data model view SHALL let the user filter active details by database, schema, table, and column. Each rule SHALL name one field, one operator (`starts with`, `ends with`, `contains`, or `equals`), and a text value. Matching SHALL ignore case. Rules inside a group SHALL combine with AND; groups SHALL combine with OR. With no rules, every active row SHALL stay visible.

#### Scenario: AND group then OR group
- **WHEN** the user adds a group with `table starts with pub_` and `column ends with _sk`, and another group with `table starts with period`
- **THEN** the view shows columns that match the first group or the second group, and no other columns

#### Scenario: Empty filter
- **WHEN** the user clears every filter rule
- **THEN** every active column of the model is visible again

#### Scenario: Database field available
- **WHEN** the user opens the filter editor
- **THEN** `database` is among the field choices

### Requirement: Export details and relationships
The Data model view SHALL let the user download an xlsx of the currently visible details and the active relationships whose both ends are visible. The details sheet SHALL include separated `database`, `schema`, and `table` columns plus `table_path`, and the other on-screen detail fields including derived `is_fk` and `reference`. The relationships sheet SHALL list each active pair with its tables, columns, and `relationship_id`.

#### Scenario: Filtered export
- **WHEN** the filter shows only `pub_` tables and the user exports
- **THEN** the workbook holds only those detail rows and only relationships whose source and target tables are both among them

#### Scenario: Full view export
- **WHEN** no filter is set and the user exports
- **THEN** the workbook holds every active detail row and every active relationship pair of the model
