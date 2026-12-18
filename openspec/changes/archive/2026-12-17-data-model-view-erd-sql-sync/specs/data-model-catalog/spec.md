# Spec Delta

## ADDED Requirements

### Requirement: Compound filters on the details view
The Data model view SHALL let the user filter active details by schema, table, and column. Each rule SHALL name one field, one operator (`starts with`, `ends with`, `contains`, or `equals`), and a text value. Matching SHALL ignore case. Rules inside a group SHALL combine with AND; groups SHALL combine with OR. With no rules, every active row SHALL stay visible.

#### Scenario: AND group then OR group
- **WHEN** the user adds a group with `table starts with pub_` and `column ends with _sk`, and another group with `table starts with period`
- **THEN** the view shows columns that match the first group or the second group, and no other columns

#### Scenario: Empty filter
- **WHEN** the user clears every filter rule
- **THEN** every active column of the model is visible again

### Requirement: Filtered relationship picker
While a filter is active, the relationship picker SHALL offer only source columns, reference tables, and reference columns that appear in the filtered view, still excluding the source column's own table. With no filter, the picker SHALL keep offering every active table and column of the model under the existing rules.

#### Scenario: Filter hides a table
- **WHEN** the filter keeps only tables that start with `pub_` and the model also has `sales.orders`
- **THEN** `sales.orders` is not offered as a reference table

#### Scenario: Filter keeps two tables
- **WHEN** the filtered view shows columns from `pub_fact` and `pub_dim`, and the user picks a source column on `pub_fact`
- **THEN** the reference table choices include `pub_dim` and exclude `pub_fact`

### Requirement: Export details and relationships
The Data model view SHALL let the user download an xlsx of the currently visible details and the active relationships whose both ends are visible. The details sheet SHALL use the same columns as the on-screen view, including derived `is_fk` and `reference`. The relationships sheet SHALL list each active pair with its tables, columns, and `relationship_id`.

#### Scenario: Filtered export
- **WHEN** the filter shows only `pub_` tables and the user exports
- **THEN** the workbook holds only those detail rows and only relationships whose source and target tables are both among them

#### Scenario: Full view export
- **WHEN** no filter is set and the user exports
- **THEN** the workbook holds every active detail row and every active relationship pair of the model

### Requirement: Import details and/or relationships from export
The Data model view SHALL let the user upload a previously exported xlsx and choose to import details, relationships, or both. Detail import SHALL follow the same validation and history rules as the filled template. Relationship import SHALL create or keep links under the existing foreign-key rules and SHALL reject pairs whose columns are missing from the model after the detail import of that run.

#### Scenario: Details only
- **WHEN** the user imports an export and chooses details only
- **THEN** detail rows are saved and no relationship rows are added from the relationships sheet

#### Scenario: Relationships after details
- **WHEN** the user imports both, and the file has a valid pair whose columns are in the details sheet
- **THEN** the pair becomes an active relationship after the details are saved

#### Scenario: Orphan relationship rejected
- **WHEN** the user imports relationships only and a pair names a column the model does not have
- **THEN** that pair is rejected with a reason and other valid pairs still import

### Requirement: Drop a table from the model
The Data model view SHALL let the user drop an entire table from the selected model. Dropping SHALL deactivate every active detail row of that table and SHALL NOT delete history. Relationships that used those columns SHALL stop counting as active under the existing active-relationship rules.

#### Scenario: Drop one table
- **WHEN** the user drops `sales.orders`, which has three active columns
- **THEN** those three rows become inactive, the view no longer lists `sales.orders`, and links that pointed at those columns are no longer shown as active foreign keys

#### Scenario: Other tables stay
- **WHEN** the user drops `sales.orders` in a model that also has `sales.items`
- **THEN** `sales.items` remains active and unchanged
