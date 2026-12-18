# Spec Delta

## ADDED Requirements

### Requirement: Compound path filters on Model ERD
The 4. Model ERD page SHALL let the user filter which tables appear using the same compound filter rules as the Data model view, with fields `database`, `schema`, and `table`. Each rule SHALL name one field, one operator (`starts with`, `ends with`, `contains`, or `equals`), and a text value. Matching SHALL ignore case. Rules inside a group SHALL combine with AND; groups SHALL combine with OR. With no rules, every table of the model SHALL stay available to the diagram. A relationship SHALL be drawn only when both of its tables remain after the filter.

#### Scenario: Filter by database and table prefix
- **WHEN** the user adds a group with `database equals CRM` and `table starts with mkt_`
- **THEN** the diagram shows only tables in database `CRM` whose table name starts with `mkt_`, and only relationships whose both ends are among those tables

#### Scenario: Empty filter result
- **WHEN** the filter matches no tables
- **THEN** the page says there is nothing to draw and does not render a diagram

#### Scenario: Clear filters
- **WHEN** the user clears every filter rule
- **THEN** every table of the model is available again (subject to keys-only and other existing controls)

### Requirement: Download filtered ERD as SVG and PNG
The 4. Model ERD page SHALL let the user download the currently filtered diagram as SVG and as PNG. Those downloads SHALL match the tables, columns, and relationships shown in the rendered preview (including keys-only when that option is on). The existing `.mmd` download SHALL remain available.

#### Scenario: SVG of filtered view
- **WHEN** the filter keeps two tables and the user downloads SVG
- **THEN** the file is an SVG of that filtered diagram

#### Scenario: PNG of filtered view
- **WHEN** the same filtered view is shown and the user downloads PNG
- **THEN** the file is a PNG of that filtered diagram

#### Scenario: Keys-only export
- **WHEN** keys-only is on and the user downloads SVG or PNG
- **THEN** the image shows only PK and FK attributes for the filtered tables

## MODIFIED Requirements

### Requirement: Filters for large models
The page SHALL let the user choose which tables to show through the compound path filters, defaulting to all tables when no filter rules are set, and SHALL offer a keys only option that keeps only `PK` and `FK` attributes. A relationship SHALL be drawn only when both of its tables are shown. The previous full-path multiselect MAY be removed once the compound filters cover the same selection need.

#### Scenario: Keys only
- **WHEN** the user turns on keys only
- **THEN** each entity lists only its `PK` and `FK` attributes

#### Scenario: Default shows all tables
- **WHEN** the user opens Model ERD with no filter rules
- **THEN** every table of the model is included in the diagram until a filter narrows it
