# data-model-catalog Specification

## Purpose

Replaces the Excel data model with a catalog of named models and their column details, filled from a template or in the app, keeping every change as history.

## Requirements

### Requirement: Create a named model
The user SHALL create a model by giving a `model_name` and a `sql_provider` of `snowflake`, `duckdb`, `postgresql`, or `redshift`. The system SHALL assign a new `data_model_id` and store it in `db_modeling.schema_modeling.data_model_name`.

#### Scenario: New model
- **WHEN** the user creates model `sales` with provider `snowflake`
- **THEN** `data_model_name` has one active row for `sales` with a new `data_model_id` and provider `snowflake`

#### Scenario: Duplicate active name
- **WHEN** the user creates a model whose name matches an active model
- **THEN** the model is not created and the app says the name is taken

### Requirement: Column detail fields
Each row of `db_modeling.schema_modeling.data_model_details` SHALL hold `data_model_id`, `attribute_pk`, the table location, `column_name`, `column_description`, `column_type`, `is_pk`, `is_active`, and `load_date`. Foreign keys SHALL be held as relationships, not on the detail row. The legacy `is_fk`, `reference_table`, and `reference_column` columns SHALL be NULL on rows written after this change.

#### Scenario: Stored row
- **WHEN** a column detail is saved
- **THEN** its row has every field above, with `is_pk` as true or false, and `is_fk`, `reference_table`, and `reference_column` NULL

### Requirement: Table location in either form
The system SHALL accept a table location either as separate database, schema, and table values, or as one `table` value holding the full path. It SHALL store database, schema, and table separately.

#### Scenario: Full path in one value
- **WHEN** a row gives `table` as `db1.sch1.orders`
- **THEN** it is stored as database `db1`, schema `sch1`, table `orders`

#### Scenario: Split columns
- **WHEN** a row gives database `db1`, schema `sch1`, and table `orders`
- **THEN** it is stored the same way as the full path

### Requirement: Download the xlsx template
For a selected model, the system SHALL offer an xlsx template whose headers are the editable detail fields. `table` and `column_name` SHALL be marked as required.

#### Scenario: Download template
- **WHEN** the user downloads the template for model `sales`
- **THEN** the file opens in Excel with one header row of the editable fields and no data rows

### Requirement: Import the filled template
The system SHALL import a filled template into the selected model. Rows missing `table` or `column_name` SHALL be rejected and listed with their row numbers. Valid rows SHALL still be imported.

#### Scenario: Minimal rows
- **WHEN** the template has rows with only `table` and `column_name`
- **THEN** those rows are stored as active with the other fields empty and `is_pk` and `is_fk` false

#### Scenario: Row without column name
- **WHEN** row 7 of the template has a table and no column name
- **THEN** row 7 is reported as rejected and the other rows are imported

### Requirement: View and edit a model's details
After selecting a model, the system SHALL show its active details and SHALL let the user edit any field one row at a time in the app, except `is_fk` and the reference. Those SHALL be shown read-only, worked out from active relationships, and changed only through the relationship panel.

#### Scenario: Edit one field
- **WHEN** the user marks `order_id` of `orders` as a key and saves
- **THEN** the view shows `order_id` with `is_pk` true

#### Scenario: Foreign key shown from relationships
- **WHEN** `sales.items.order_id` is the source of an active relationship to `sales.orders.order_id`
- **THEN** the grid shows it with `is_fk` true and reference `sales.orders.order_id`, and neither can be typed into

### Requirement: Fill attributes in bulk
The system SHALL let the user select several rows and set one field to one value for all of them in a single save. `is_fk`, `reference_table`, and `reference_column` SHALL NOT be offered as fields to fill in bulk.

#### Scenario: Mark several keys
- **WHEN** the user selects three columns and sets `is_pk` to true
- **THEN** all three show `is_pk` true after one save

#### Scenario: Foreign-key fields not offered
- **WHEN** the user opens "Fill in bulk"
- **THEN** the field choices do not include `is_fk`, `reference_table`, or `reference_column`

### Requirement: Changes keep history
A change SHALL NOT delete or overwrite a row. The system SHALL set the previous row's `is_active` to false and insert the new values as an active row, both stamped with `load_date` in GMT-6.

#### Scenario: Change a description
- **WHEN** the user changes the description of `order_id`
- **THEN** the table holds the old row with `is_active` false and a new row with the new description and `is_active` true

#### Scenario: Save without differences
- **WHEN** the user saves a row whose values did not change
- **THEN** no row is added and no row is deactivated

### Requirement: Model header changes keep history
Changing a model's `model_name` or `sql_provider` SHALL deactivate the previous header row and insert an active one with the same `data_model_id`.

#### Scenario: Change the provider
- **WHEN** the user changes model `sales` from `snowflake` to `duckdb`
- **THEN** `sales` keeps its `data_model_id`, the old header row is inactive, and the active row says `duckdb`

### Requirement: Foreign keys point inside the model
A relationship pair SHALL link two active columns of the same model, and the reference column's table SHALL differ from the source column's table. Every pair of one relationship SHALL link the same two tables. A pair that breaks a rule SHALL NOT be saved and the app SHALL say why. A template row with `is_fk` true SHALL name `reference_table` and `reference_column` and SHALL become a one-pair relationship under the same rules.

#### Scenario: Missing reference column
- **WHEN** a template row has `is_fk` true and `reference_column` names a column that table does not have
- **THEN** no relationship is saved for that row and the app names the missing column

#### Scenario: Reference to its own table
- **WHEN** a template row for `sales.orders.parent_id` has `is_fk` true and reference `sales.orders` / `order_id`
- **THEN** no relationship is saved for that row and the app says a column cannot reference its own table

#### Scenario: Valid template reference
- **WHEN** a template row for `sales.items.order_id` has `is_fk` true and reference `sales.orders` / `order_id`
- **THEN** one active one-pair relationship links those two columns

### Requirement: Later work reads only active rows
Data-profile SQL, variation SQL, and the analysis SHALL use only active detail rows and the active header of the model.

#### Scenario: Key removed
- **WHEN** a column was a key and its active row now has `is_pk` false
- **THEN** generated SQL does not treat it as a key

### Requirement: Attribute key
Each detail row SHALL hold an `attribute_pk` computed from its `data_model_id`, database, schema, table, and column name. Names SHALL be compared without regard to case, and a missing database or schema SHALL count as empty. Every history version of a column SHALL have the same `attribute_pk`.

#### Scenario: Same column across versions
- **WHEN** the user changes the description of `sales.orders.customer_id`
- **THEN** the old inactive row and the new active row have the same `attribute_pk`

#### Scenario: Same table in two models
- **WHEN** models `sales` and `finance` both contain `sales.orders.customer_id`
- **THEN** the two rows have different `attribute_pk` values

#### Scenario: Case does not matter
- **WHEN** a template row `SALES.ORDERS.CUSTOMER_ID` is imported into a model whose active row is `sales.orders.customer_id`
- **THEN** it updates that same column: the old row becomes inactive, and the model still has one active row for it, with the same `attribute_pk`

### Requirement: Relationships link attribute keys
Relationships SHALL be stored in `db_modeling.schema_modeling.data_model_relations`. Each row SHALL hold `data_model_id`, `relationship_id`, `pair_order`, `from_attribute_pk`, `to_attribute_pk`, `is_active`, and `load_date`. Rows with the same `relationship_id` form one relationship, ordered by `pair_order`. A change SHALL deactivate rows and insert new ones, never delete or overwrite them.

#### Scenario: One-column relationship
- **WHEN** the user links `sales.items.order_id` to `sales.orders.order_id`
- **THEN** `data_model_relations` has one active row with a new `relationship_id`, `pair_order` 1, and the two columns' `attribute_pk` values

#### Scenario: A column with two references
- **WHEN** `sales.returns.ref_id` is linked to `sales.orders.order_id` and, in a second relationship, to `sales.items.item_id`
- **THEN** there are two active relationships with different `relationship_id` values, both starting from the same `from_attribute_pk`

### Requirement: Pick a relationship one column at a time
The app SHALL let the user pick one active source column of the selected model, then a reference table, then a reference column. The table choices SHALL be the model's active tables, excluding the source column's own table. The column choices SHALL be the active columns of the picked table. Saving SHALL create a new one-pair relationship.

#### Scenario: Own table is not offered
- **WHEN** the user picks source column `sales.orders.customer_id` in a model with active tables `sales.orders`, `sales.customers`, and `sales.items`
- **THEN** the reference table choices are `sales.customers` and `sales.items` only

#### Scenario: Other models are not offered
- **WHEN** another model contains table `hr.employees`
- **THEN** `hr.employees` is not a reference table choice

#### Scenario: Column choices follow the picked table
- **WHEN** the user picks reference table `sales.customers`, whose active columns are `customer_id`, `name`, and `region`
- **THEN** the reference column choices are `customer_id`, `name`, and `region` only

#### Scenario: Newly saved table appears
- **WHEN** the user imports a template that adds table `sales.regions`
- **THEN** `sales.regions` is offered as a reference table without restarting the app

### Requirement: Several columns in one relationship
When an active relationship already links the source column's table to the picked reference table, the app SHALL let the user add the new pair to that relationship instead of starting a new one. The pair SHALL get the next `pair_order`. Within one relationship, each source column and each reference column SHALL appear at most once.

#### Scenario: Two-column foreign key
- **WHEN** the user links `sales.items.order_pk1` to `sales.orders.pk1`, then links `sales.items.order_pk2` to `sales.orders.pk2` and adds it to the same relationship
- **THEN** one relationship holds both pairs, with `pair_order` 1 and 2

#### Scenario: Column repeated in a relationship
- **WHEN** the user adds `sales.items.order_pk1` again to a relationship that already starts from it
- **THEN** the pair is not saved and the app says the column is already in that relationship

### Requirement: Remove a link
The app SHALL let the user remove one pair from a relationship. Removing SHALL deactivate that pair's row. A relationship with no active pairs left SHALL no longer count as a relationship.

#### Scenario: Remove the only pair
- **WHEN** the user removes the link from `sales.items.order_id` to `sales.orders.order_id`
- **THEN** its row is inactive, kept as history, and `sales.items.order_id` shows `is_fk` false

### Requirement: Active relationships
A relationship pair SHALL count as active only when its own row is active and both of its attribute keys have an active detail row in the model. Any later work that reads relationships SHALL use only active pairs.

#### Scenario: Column leaves the model
- **WHEN** a link points to `sales.orders.order_id`, and that column no longer has an active detail row
- **THEN** the link is not shown as a foreign key and is not used by later work

### Requirement: Existing catalogs are upgraded
Opening a catalog created before this change SHALL add `attribute_pk` to every detail row, create `data_model_relations`, and copy each active detail row with `is_fk` true and a valid reference into a one-pair relationship. Copying SHALL happen once. A reference that does not resolve, or that points to the row's own table, SHALL NOT be copied.

#### Scenario: Valid legacy foreign key
- **WHEN** an existing catalog has an active row `sales.items.order_id` with `is_fk` true and reference `sales.orders` / `order_id`
- **THEN** after opening it, an active relationship links those two columns

#### Scenario: Opening twice
- **WHEN** the same upgraded catalog is opened again
- **THEN** no relationship is copied a second time

### Requirement: A link line names both tables
For the selected source column, the Relationships panel SHALL list each active link as `<source table>.<column> → <target table>.<column>`, using each table's full path. It SHALL NOT show a "Links from" caption that names only the source. Links that share a `relationship_id` SHALL be listed together under a heading of the two tables, `<source table> → <target table>`.

#### Scenario: Three links from one column
- **WHEN** `mkt_campaigns.campaign_id` is linked to `mkt_touchpoint.lead_id`, `mkt_touchpoint.campaign_id`, and `mkt_lead.source_campaign_id`, and the user selects `mkt_campaigns.campaign_id`
- **THEN** the panel shows three lines, each starting with `CRM_DATA_ANALYSIS.src_data.mkt_campaigns.campaign_id →` and ending with that link's target column

#### Scenario: Two columns in one relationship
- **WHEN** one relationship links `sales.items.order_pk1` to `sales.orders.pk1` and `sales.items.order_pk2` to `sales.orders.pk2`, and the user selects `sales.items.order_pk1`
- **THEN** the two pairs are under the heading `sales.items → sales.orders`, and each pair line names both columns
