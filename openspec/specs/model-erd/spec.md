# model-erd Specification

## Purpose

Draws the entity-relationship diagram of a selected model in Mermaid: its tables, columns, and keys, with relationships whose cardinality comes from the relationship profiling counts.

## Requirements

### Requirement: ERD page per model
The app SHALL have a 4. Model ERD page, its own menu entry after 3. Data model. The page SHALL let the user select a model and SHALL show that model's ERD as a Mermaid `erDiagram`.

#### Scenario: Model selected
- **WHEN** the user opens Model ERD and selects model `sales`
- **THEN** the page shows the ERD of `sales`

#### Scenario: Model without columns
- **WHEN** the selected model has no active column
- **THEN** the page says the model has no columns yet and draws nothing

### Requirement: Entities and attributes
Each active table SHALL be an entity labeled with its full path. Each active column SHALL be an attribute with its name, the flags `PK` (when `is_pk` is true) and `FK` (when it participates in a drawn relationship), and its description as a comment. The column type SHALL appear only when Show types is on; an empty type SHALL show as `unknown` when types are shown.

#### Scenario: Key column with description
- **WHEN** `sales.orders.order_id` has type `NUMBER(38,0)`, `is_pk` true, description `Order number`, and Show types is on
- **THEN** the `sales.orders` entity lists `NUMBER order_id PK "Order number"`

#### Scenario: Key column without type
- **WHEN** the same column is shown with Show types off
- **THEN** the entity lists `order_id PK` (description may still appear as a comment)

### Requirement: Strict cardinality from profiling
For a relationship with a result CSV, the left (t1) end SHALL allow zero when any key is unused dimension and SHALL be many when any matching key has `t1_rows` above 1. The right (t2) end SHALL allow zero when any key is missing dimension and SHALL be many when any matching key has `t2_rows` above 1. The line SHALL be solid and SHALL carry the both-sides label from the Both sides of a relationship on the ERD requirement, including the key column equality.

#### Scenario: One campaign to many leads
- **WHEN** `mkt_campaigns(campaign_id) -> mkt_lead(source_campaign_id)` has 323 matching keys, each with `t1_rows` 1 and `t2_rows` above 1, 3 missing dimension keys, and no unused dimension key
- **THEN** the line is `mkt_campaigns ||--o{ mkt_lead` and its label names `mkt_lead` joining `mkt_campaigns` through `campaign_id = source_campaign_id` with both-side match percentages

#### Scenario: One stray duplicate
- **WHEN** every matching key has `t2_rows` 1 except one key with `t2_rows` 2
- **THEN** the right end is many, and the label still shows both-side match percentages

### Requirement: FK side decided by the data
The `FK` flag SHALL go on every join column that participates in a drawn relationship (both ends). Two relationships on the same column pairs in opposite directions SHALL be drawn as one line.

#### Scenario: Declared from the one side
- **WHEN** the relationship is declared `mkt_campaigns(campaign_id) -> mkt_lead(source_campaign_id)` and the counts show many leads per campaign
- **THEN** `mkt_lead.source_campaign_id` and `mkt_campaigns.campaign_id` are flagged `FK`

#### Scenario: Declared both ways
- **WHEN** both `mkt_campaigns(campaign_id) -> mkt_lead(source_campaign_id)` and `mkt_lead(source_campaign_id) -> mkt_campaigns(campaign_id)` are active
- **THEN** the ERD has one line between the two entities

### Requirement: Relationships without a usable result
A relationship with no result CSV SHALL be drawn dashed, with zero or more on both ends, labeled `not profiled`, and its declared source columns SHALL be flagged `FK`. A relationship whose result has no matching key SHALL be drawn dashed, labeled `0% match`, with its declared source columns flagged `FK`, and the page SHALL list it in a warning.

#### Scenario: No key matches
- **WHEN** `mkt_campaigns(campaign_id) -> mkt_touchpoint(lead_id)` has 0 matching keys
- **THEN** it is drawn dashed with the label `0% match`, and the page warns that it matches no key

### Requirement: Filters for large models
The page SHALL let the user choose which tables to show through the compound path filters, defaulting to all tables when no filter rules are set, and SHALL offer a keys only option that keeps only `PK` and `FK` attributes. A relationship SHALL be drawn only when both of its tables are shown. The previous full-path multiselect MAY be removed once the compound filters cover the same selection need.

#### Scenario: Keys only
- **WHEN** the user turns on keys only
- **THEN** each entity lists only its `PK` and `FK` attributes

#### Scenario: Default shows all tables
- **WHEN** the user opens Model ERD with no filter rules
- **THEN** every table of the model is included in the diagram until a filter narrows it

### Requirement: Rendering and export
The page SHALL render the diagram with mermaid.js loaded from a CDN inside `st.iframe`, SHALL show the Mermaid code, SHALL offer it as a `.mmd` download, and SHALL save it to `./output/<model_name>/erd/<model_name>_erd.mmd`. When mermaid.js cannot load, the diagram area SHALL say so while the code and download keep working.

#### Scenario: Offline browser
- **WHEN** the browser cannot reach the CDN
- **THEN** the diagram area says Mermaid could not load and points to the code below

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

### Requirement: Both sides of a relationship on the ERD
For a profiled relationship, the line label SHALL name the dimension joining the fact through the key column(s), the share of fact key rows that match a dimension key, and the share of dimension key rows that match a fact key. Fact matching SHALL be `round(100 * sum of t1_rows for match keys / sum of t1_rows for every key, 2)` followed by `%`, and dimension matching SHALL use `t2_rows` the same way, with `0%` when the side's total is 0.

#### Scenario: Fact to dimension coverage
- **WHEN** matching keys cover 97 of 100 fact rows and 50 of 60 dimension rows, joining `orders.customer_id` to `customers.customer_id`
- **THEN** the label states that `customers` joins `orders` through `customer_id`, with `97%` of fact key rows matching and `83.33%` of dimension key rows matching

#### Scenario: Empty side total
- **WHEN** every key is unused dimension so the fact row total is 0
- **THEN** the fact matching share is `0%`

### Requirement: Dedicated ERD page remains alongside Data model preview
The 4. Model ERD page SHALL continue to show the selected model's diagram. The Data model page MAY embed the same Mermaid rendering for its filtered subset; that embed SHALL NOT replace or remove the dedicated page.

#### Scenario: Both surfaces available
- **WHEN** a model has active columns
- **THEN** the user can open 4. Model ERD for the full diagram and still see a filtered preview on 3. Data model before Relationships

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

### Requirement: Bright and Dark ERD theme
The 4. Model ERD page SHALL let the user choose Bright or Dark for the diagram. The rendered Mermaid preview SHALL use that choice. SVG and PNG downloads SHALL use the same theme as the preview, including a matching background on PNG. The Data model ERD preview SHALL offer the same Bright/Dark choice for its display. Default SHALL follow the Streamlit app theme (Dark when the app is dark, Bright otherwise) until the user changes it.

#### Scenario: Choose Dark on Model ERD
- **WHEN** the user selects Dark on Model ERD
- **THEN** the iframe Mermaid diagram renders with the dark theme

#### Scenario: Choose Bright on Model ERD
- **WHEN** the user selects Bright on Model ERD
- **THEN** the iframe Mermaid diagram renders with the bright theme

#### Scenario: PNG matches Dark
- **WHEN** Dark is selected and the user downloads PNG
- **THEN** the PNG uses a dark background consistent with the dark preview

#### Scenario: SVG matches Bright
- **WHEN** Bright is selected and the user downloads SVG
- **THEN** the SVG reflects the bright Mermaid theme shown in the preview

#### Scenario: Data model preview theme
- **WHEN** the user selects Dark on the Data model ERD preview
- **THEN** that preview renders with the dark theme

#### Scenario: Default follows Streamlit
- **WHEN** the user has not changed the ERD theme and Streamlit is in dark mode
- **THEN** the ERD theme defaults to Dark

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

### Requirement: Diagram ODBC connection
The 4. Model ERD page and the Data model ERD preview SHALL offer a control to choose which active ODBC connection (matching the model provider) supplies profile metrics and relationship cardinality for the diagram. Results SHALL be read from that connection’s output folders. When no results exist for the chosen connection, the page SHALL note that.

#### Scenario: Switch diagram connection
- **WHEN** the user selects connection `prod` on Model ERD and `prod` has a profile report
- **THEN** entity quality marks come from that connection’s results

#### Scenario: No results for connection
- **WHEN** the chosen connection has no profile CSVs yet
- **THEN** the page notes tables are not profiled for that connection
