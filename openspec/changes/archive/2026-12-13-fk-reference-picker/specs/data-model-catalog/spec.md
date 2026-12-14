# Spec Delta

## ADDED Requirements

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

## MODIFIED Requirements

### Requirement: Column detail fields
Each row of `db_modeling.schema_modeling.data_model_details` SHALL hold `data_model_id`, `attribute_pk`, the table location, `column_name`, `column_description`, `column_type`, `is_pk`, `is_active`, and `load_date`. Foreign keys SHALL be held as relationships, not on the detail row. The legacy `is_fk`, `reference_table`, and `reference_column` columns SHALL be NULL on rows written after this change.

#### Scenario: Stored row
- **WHEN** a column detail is saved
- **THEN** its row has every field above, with `is_pk` as true or false, and `is_fk`, `reference_table`, and `reference_column` NULL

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
