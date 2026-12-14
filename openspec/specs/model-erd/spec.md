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
Each active table SHALL be an entity labeled with its full path. Each active column SHALL be an attribute with its type, its name, the flags `PK` (when `is_pk` is true) and `FK` (when it is on the FK side of a drawn relationship), and its description as a comment. An empty type SHALL show as `unknown`.

#### Scenario: Key column with description
- **WHEN** `sales.orders.order_id` has type `NUMBER(38,0)`, `is_pk` true, and description `Order number`
- **THEN** the `sales.orders` entity lists `NUMBER order_id PK "Order number"`

### Requirement: Strict cardinality from profiling
For a relationship with a result CSV, the left (t1) end SHALL allow zero when any key is unused dimension and SHALL be many when any matching key has `t1_rows` above 1. The right (t2) end SHALL allow zero when any key is missing dimension and SHALL be many when any matching key has `t2_rows` above 1. The line SHALL be solid and labeled with its columns and the share of matching keys.

#### Scenario: One campaign to many leads
- **WHEN** `mkt_campaigns(campaign_id) -> mkt_lead(source_campaign_id)` has 323 matching keys, each with `t1_rows` 1 and `t2_rows` above 1, 3 missing dimension keys, and no unused dimension key
- **THEN** the line is `mkt_campaigns ||--o{ mkt_lead` labeled `campaign_id = source_campaign_id (99.08% of keys match)`

#### Scenario: One stray duplicate
- **WHEN** every matching key has `t2_rows` 1 except one key with `t2_rows` 2
- **THEN** the right end is many, and the label still shows the share of matching keys

### Requirement: FK side decided by the data
The `FK` flag SHALL go on the columns of the side that holds many rows per key: the t2 columns when the left end is one and the right end is many, otherwise the t1 columns. Two relationships on the same column pairs in opposite directions SHALL be drawn as one line.

#### Scenario: Declared from the one side
- **WHEN** the relationship is declared `mkt_campaigns(campaign_id) -> mkt_lead(source_campaign_id)` and the counts show many leads per campaign
- **THEN** `mkt_lead.source_campaign_id` is flagged `FK` and `mkt_campaigns.campaign_id` is not

#### Scenario: Declared both ways
- **WHEN** both `mkt_campaigns(campaign_id) -> mkt_lead(source_campaign_id)` and `mkt_lead(source_campaign_id) -> mkt_campaigns(campaign_id)` are active
- **THEN** the ERD has one line between the two entities

### Requirement: Relationships without a usable result
A relationship with no result CSV SHALL be drawn dashed, with zero or more on both ends, labeled `not profiled`, and its declared source columns SHALL be flagged `FK`. A relationship whose result has no matching key SHALL be drawn dashed, labeled `0% match`, with its declared source columns flagged `FK`, and the page SHALL list it in a warning.

#### Scenario: No key matches
- **WHEN** `mkt_campaigns(campaign_id) -> mkt_touchpoint(lead_id)` has 0 matching keys
- **THEN** it is drawn dashed with the label `0% match`, and the page warns that it matches no key

### Requirement: Filters for large models
The page SHALL let the user choose which tables to show, all by default, and SHALL offer a keys only option that keeps only `PK` and `FK` attributes. A relationship SHALL be drawn only when both of its tables are shown.

#### Scenario: Keys only
- **WHEN** the user turns on keys only
- **THEN** each entity lists only its `PK` and `FK` attributes

### Requirement: Rendering and export
The page SHALL render the diagram with mermaid.js loaded from a CDN inside `st.iframe`, SHALL show the Mermaid code, SHALL offer it as a `.mmd` download, and SHALL save it to `./output/<model_name>/erd/<model_name>_erd.mmd`. When mermaid.js cannot load, the diagram area SHALL say so while the code and download keep working.

#### Scenario: Offline browser
- **WHEN** the browser cannot reach the CDN
- **THEN** the diagram area says Mermaid could not load and points to the code below
