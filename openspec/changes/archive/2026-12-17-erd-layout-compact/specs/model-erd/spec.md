# Spec Delta

## ADDED Requirements

### Requirement: Layout direction on the ERD
The 4. Model ERD page and the Data model ERD preview SHALL let the user choose Top–Bottom or Left–Right layout. The Mermaid diagram SHALL include a matching `direction` statement. Default SHALL be Left–Right. The choice SHALL be shared across those surfaces for the session.

#### Scenario: Choose Left–Right
- **WHEN** the user selects Left–Right on Model ERD
- **THEN** the Mermaid code contains `direction LR`

#### Scenario: Choose Top–Bottom
- **WHEN** the user selects Top–Bottom
- **THEN** the Mermaid code contains `direction TB`

#### Scenario: Default Left–Right
- **WHEN** the user has not changed layout direction
- **THEN** the diagram uses Left–Right (`direction LR`)

### Requirement: Compact ERD spacing
The rendered ERD SHALL use a layout and spacing suited to multi-table models so entities sit closer with less unused vertical striping than the previous default Mermaid packing.

#### Scenario: Multi-table hub still readable
- **WHEN** a model has a central table linked to several others and Left–Right is selected
- **THEN** the preview places entities in a horizontal arrangement without relying on a single tall vertical stack

### Requirement: Optional column types
The 4. Model ERD page and the Data model ERD preview SHALL offer a Show types option that is off by default. When off, each attribute SHALL omit the type token and show the column name (and key/quality markers). When on, each attribute SHALL include its type as today, with empty type shown as `unknown`.

#### Scenario: Types hidden by default
- **WHEN** the user opens Model ERD without enabling Show types
- **THEN** a PK column appears without a leading type token (for example `order_id PK` rather than `NUMBER order_id PK`)

#### Scenario: Show types on
- **WHEN** the user turns on Show types for a column typed `NUMBER(38,0)` named `order_id` with `is_pk` true
- **THEN** the entity lists `NUMBER order_id PK`

## MODIFIED Requirements

### Requirement: Entities and attributes
Each active table SHALL be an entity labeled with its full path. Each active column SHALL be an attribute with its name, the flags `PK` (when `is_pk` is true) and `FK` (when it participates in a drawn relationship), and its description as a comment. The column type SHALL appear only when Show types is on; an empty type SHALL show as `unknown` when types are shown.

#### Scenario: Key column with description
- **WHEN** `sales.orders.order_id` has type `NUMBER(38,0)`, `is_pk` true, description `Order number`, and Show types is on
- **THEN** the `sales.orders` entity lists `NUMBER order_id PK "Order number"`

#### Scenario: Key column without type
- **WHEN** the same column is shown with Show types off
- **THEN** the entity lists `order_id PK` (description may still appear as a comment)

### Requirement: Profile metrics on entities
When a table has a saved data-profile analysis row, PK quality (`pct_nulls_pk`, `is_valid_pk`) and table duplicate status (`total_rows` differs from `unique_rows`) SHALL appear on the PK attribute line(s) together with the `PK` flag, using the same warn/ok marking as before. A single row-count metric SHALL remain on the entity (preferring `unique_rows`, else `total_rows`). Separate `metric nulls_pk`, `metric duplicates`, and `metric valid_pk` attribute rows SHALL NOT be emitted. When no analysis row exists, those quality marks and the row-count metric SHALL be omitted and the page SHALL note that the table is not profiled yet.

#### Scenario: Profiled table
- **WHEN** `sales.orders` has `pct_nulls_pk` `3%`, `is_valid_pk` true, `total_rows` 100, and `unique_rows` 80
- **THEN** its PK attribute line(s) carry nulls, valid-PK, and duplicates quality marks, and the entity shows row count 80 without separate `metric nulls_pk` / `metric duplicates` / `metric valid_pk` rows

#### Scenario: Unique rows missing
- **WHEN** a table's analysis has `total_rows` 50 and no `unique_rows`
- **THEN** its entity shows row count 50

#### Scenario: Not profiled
- **WHEN** `sales.logs` has no analysis row
- **THEN** its entity has no PK quality marks or row-count metric, and the page lists it as not profiled
