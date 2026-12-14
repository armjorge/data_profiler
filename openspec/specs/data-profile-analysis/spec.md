# data-profile-analysis Specification

## Purpose

Combines the saved data-profile results of a model into one report row per table that states duplicates, key validity, and where nulls sit in the key.

## Requirements

### Requirement: Build the report from saved results
For a selected model and mode, the system SHALL read every CSV in `./output/<model_name>/data_profile_odbc_<mode>/` and SHALL build one report row per table.

#### Scenario: Two batches
- **WHEN** model `sales` has two safe CSVs covering 15 tables
- **THEN** the safe report has 15 rows

### Requirement: Report columns
The report SHALL have the columns `db`, `schema`, `table`, `total_rows`, `unique_rows`, `duplicates`, `pk_tested`, `pk_uniqueness`, `pct_nulls_pk`, `is_valid_pk`, and `nulls_pk_con`, in that order.

#### Scenario: Header
- **WHEN** the report is built
- **THEN** its header lists those eleven columns in that order

### Requirement: Duplicates flag
`duplicates` SHALL be true when `total_rows` equals `unique_rows`, and false otherwise.

#### Scenario: Equal counts
- **WHEN** `total_rows` is 100 and `unique_rows` is 100
- **THEN** `duplicates` is true

#### Scenario: Repeated rows
- **WHEN** `total_rows` is 100 and `unique_rows` is 80
- **THEN** `duplicates` is false

### Requirement: Key validity
`is_valid_pk` SHALL be true when `unique_rows` equals `pk_uniqueness`, and false otherwise. A difference between `total_rows` and `unique_rows` SHALL NOT change it.

#### Scenario: Repeated rows with a holding key
- **WHEN** `total_rows` is 100, `unique_rows` is 80, and `pk_uniqueness` is 80
- **THEN** `is_valid_pk` is true and `duplicates` is false

#### Scenario: Key repeats
- **WHEN** `unique_rows` is 80 and `pk_uniqueness` is 75
- **THEN** `is_valid_pk` is false

### Requirement: Keys tested
`pk_tested` SHALL list the key columns used for the table, joined by `, ` in the order they appear in the model.

#### Scenario: Two keys
- **WHEN** a table was tested on `pk1` and `pk2`
- **THEN** `pk_tested` is `pk1, pk2`

### Requirement: Share of nulls in the key
`pct_nulls_pk` SHALL be `round(100 * sum of nulls_pk over the key columns / (unique_rows * number of key columns), 2)` followed by `%`. When `unique_rows` is 0 it SHALL be `0%`.

#### Scenario: Two keys
- **WHEN** `unique_rows` is 200, `pk1` has 8 nulls, and `pk2` has 4 nulls
- **THEN** `pct_nulls_pk` is `3%`

### Requirement: Nulls per key column
`nulls_pk_con` SHALL join `<column>: <pct>%` for each key column with ` | `, from the highest share to the lowest, ties by column name. Each share is `round(100 * nulls_pk / unique_rows, 2)`.

#### Scenario: Ordered shares
- **WHEN** `unique_rows` is 200, `pk1` has 4 nulls, and `pk2` has 8 nulls
- **THEN** `nulls_pk_con` is `pk2: 4% | pk1: 2%`

### Requirement: Tables without keys
For a table without key columns, `pk_tested`, `pk_uniqueness`, `pct_nulls_pk`, `is_valid_pk`, and `nulls_pk_con` SHALL be empty.

#### Scenario: Table without keys
- **WHEN** table `logs` has only `total_rows` and `unique_rows`
- **THEN** its key columns in the report are empty

### Requirement: Report is shown and saved
The system SHALL show the report in the app and SHALL save it as `./output/<model_name>/data_profile_analysis/data_profile_report_<mode>.csv`.

#### Scenario: Save report
- **WHEN** the not safe report of model `sales` is built
- **THEN** it is shown in the app and saved as `./output/sales/data_profile_analysis/data_profile_report_not_safe.csv`

### Requirement: Missing results are named
Active tables of the model with no result in the chosen mode SHALL be listed as missing and SHALL NOT appear in the report.

#### Scenario: Table never run
- **WHEN** table `returns` is active in the model and no CSV has a result for it
- **THEN** the app lists `returns` as missing
