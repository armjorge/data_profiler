# Spec Delta

## Purpose

Turns each relationship's per-key result into a small summary by result and kind of join, so a relationship gets a numeric value such as 99% of fact rows joining one to many.

## ADDED Requirements

### Requirement: Raw data per relationship
The 5. Relationships profile analysis view SHALL let the user pick an active relationship of the selected model and SHALL show the raw rows of its CSV from `./output/<model_name>/relationships_odbc/`: `joined_keys`, `result`, `t1_rows`, `t2_rows`, and `kind_of_join`.

#### Scenario: Relationship without a result
- **WHEN** the picked relationship has no CSV yet
- **THEN** the view says to run its SQL in 4. Query generated SQL first

### Requirement: Summary by result and kind of join
For each relationship the system SHALL group the raw rows by `result` and `kind_of_join` and give `keys` (number of rows), `t1_rows` (sum), and `t2_rows` (sum). It SHALL also give `pct_keys` and `pct_t1_rows`: each group's share of the relationship's keys and fact rows, as `round(100 * value / total, 2)` followed by `%`, and `0%` when the total is 0.

#### Scenario: Example from the pains
- **WHEN** the raw rows are `1-01` match one to one (1, 1), `1-02` match one to many (40, 1), `1-03` match many to one (1, 3), `1-04` match many to many (40, 3), `1-05` and `null_t1-07` missing dimension (2, 0) and (1, 0), and `1-06` and `null_t2-07` unused dimension (0, 1) each
- **THEN** the summary has six rows, including `missing dimension` with 2 keys, `t1_rows` 3, `t2_rows` 0, and `match` / `one to many` with 1 key and `t1_rows` 40

### Requirement: Summary for the whole model
The system SHALL build the summary for every active relationship with a result, show it with the relationship's name (`<fact table>(<fact columns>) -> <dimension table>(<dimension columns>)`), and save it as `./output/<model_name>/relationships_analysis/relationships_report.csv`. Active relationships without a result SHALL be listed as missing.

#### Scenario: One relationship not run
- **WHEN** a model has two active relationships and only one has a CSV
- **THEN** the report holds the summary of the first and the view lists the second as missing
