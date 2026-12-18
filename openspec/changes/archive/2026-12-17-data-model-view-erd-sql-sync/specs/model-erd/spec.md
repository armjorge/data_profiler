# Spec Delta

## ADDED Requirements

### Requirement: Profile metrics on entities
When a table has a saved data-profile analysis row, its entity SHALL show `%` nulls in the PK (`pct_nulls_pk`), whether the PK is valid (`is_valid_pk`), whether the table has duplicates (`total_rows` differs from `unique_rows`), and a row count that prefers `unique_rows` and falls back to `total_rows` when `unique_rows` is missing. When no analysis row exists, those metrics SHALL be omitted and the page SHALL note that the table is not profiled yet.

#### Scenario: Profiled table
- **WHEN** `sales.orders` has `pct_nulls_pk` `3%`, `is_valid_pk` true, `total_rows` 100, and `unique_rows` 80
- **THEN** its entity shows `3%` nulls in PK, valid PK, duplicates present, and row count 80

#### Scenario: Unique rows missing
- **WHEN** a table's analysis has `total_rows` 50 and no `unique_rows`
- **THEN** its entity shows row count 50

#### Scenario: Not profiled
- **WHEN** `sales.logs` has no analysis row
- **THEN** its entity has no nulls, PK-validity, duplicates, or row-count metrics, and the page lists it as not profiled

### Requirement: Both sides of a relationship on the ERD
For a profiled relationship, the line label SHALL name the dimension joining the fact through the key column(s), the share of fact key rows that match a dimension key, and the share of dimension key rows that match a fact key. Fact matching SHALL be `round(100 * sum of t1_rows for match keys / sum of t1_rows for every key, 2)` followed by `%`, and dimension matching SHALL use `t2_rows` the same way, with `0%` when the side's total is 0.

#### Scenario: Fact to dimension coverage
- **WHEN** matching keys cover 97 of 100 fact rows and 50 of 60 dimension rows, joining `orders.customer_id` to `customers.customer_id`
- **THEN** the label states that `customers` joins `orders` through `customer_id`, with `97%` of fact key rows matching and `83.33%` of dimension key rows matching

#### Scenario: Empty side total
- **WHEN** every key is unused dimension so the fact row total is 0
- **THEN** the fact matching share is `0%`

## MODIFIED Requirements

### Requirement: Strict cardinality from profiling
For a relationship with a result CSV, the left (t1) end SHALL allow zero when any key is unused dimension and SHALL be many when any matching key has `t1_rows` above 1. The right (t2) end SHALL allow zero when any key is missing dimension and SHALL be many when any matching key has `t2_rows` above 1. The line SHALL be solid and SHALL carry the both-sides label from the Both sides of a relationship on the ERD requirement, including the key column equality.

#### Scenario: One campaign to many leads
- **WHEN** `mkt_campaigns(campaign_id) -> mkt_lead(source_campaign_id)` has 323 matching keys, each with `t1_rows` 1 and `t2_rows` above 1, 3 missing dimension keys, and no unused dimension key
- **THEN** the line is `mkt_campaigns ||--o{ mkt_lead` and its label names `mkt_lead` joining `mkt_campaigns` through `campaign_id = source_campaign_id` with both-side match percentages

#### Scenario: One stray duplicate
- **WHEN** every matching key has `t2_rows` 1 except one key with `t2_rows` 2
- **THEN** the right end is many, and the label still shows both-side match percentages
