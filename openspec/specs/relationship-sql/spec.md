# relationship-sql Specification

## Purpose

Generates, for each active relationship of a model, SQL that classifies every join key as matching, missing dimension, or unused dimension, and gives the kind of join of each matching key.

## Requirements

### Requirement: Generate SQL for the model's relationships
The Relationships view SHALL let the user select a model and generate one SQL file per active relationship of that model. The fact table SHALL be the relationship's source table and the dimension SHALL be its reference table. A relationship with several pairs SHALL join on all of them, in pair order.

#### Scenario: Two relationships
- **WHEN** model `sales` has active relationships `items -> orders` and `orders -> customers` and the user generates
- **THEN** two SQL files are written, one per relationship

#### Scenario: Model without relationships
- **WHEN** the selected model has no active relationship
- **THEN** no file is written and the view says the model has no relationships yet

### Requirement: One row per key
Each relationship query SHALL return one row per distinct key found in either table, with the columns `joined_keys`, `result`, `t1_rows`, `t2_rows`, and `kind_of_join`, in that order. `joined_keys` SHALL join the key parts, read as text, with `-`. `t1_rows` and `t2_rows` SHALL count the fact and dimension rows with that key, 0 when the key is absent.

#### Scenario: Key repeated in the fact table
- **WHEN** key `1-02` appears in 40 fact rows and 1 dimension row
- **THEN** the result has one row for `1-02` with `t1_rows` 40 and `t2_rows` 1

### Requirement: Result of each key
`result` SHALL be `match` when the key is in both tables, `missing dimension` when it is only in the fact table, and `unused dimension` when it is only in the dimension.

#### Scenario: Three outcomes
- **WHEN** key `1-01` is in both tables, `1-05` only in the fact table, and `1-06` only in the dimension
- **THEN** their results are `match`, `missing dimension`, and `unused dimension`

### Requirement: Nulls never join
A null key part SHALL be read as `null_t1` in the fact table and `null_t2` in the dimension. A key with a null part SHALL therefore never match, and SHALL appear in `joined_keys` with its marker.

#### Scenario: Null on both sides
- **WHEN** the fact and the dimension both hold a key whose first part is null and second part is `07`
- **THEN** the result has `null_t1-07` as `missing dimension` and `null_t2-07` as `unused dimension`

### Requirement: Kind of join
For a matching key, `kind_of_join` SHALL be `one to one` when both counts are 1, `one to many` when only the dimension count is 1, `many to one` when only the fact count is 1, and `many to many` when both are above 1. It SHALL be empty for keys that do not match.

#### Scenario: Dimension repeats a key
- **WHEN** a matching key has `t1_rows` 40 and `t2_rows` 3
- **THEN** its `kind_of_join` is `many to many`

### Requirement: Relationship SQL files
Relationship SQL SHALL be written to `./output/<model_name>/relationships_sql/`, one file per relationship, named `<provider>_relationship_<hash>.sql`. The hash SHALL derive from the provider and the relationship's tables and column pairs, so the same relationship always gives the same name. After a generation, the folder SHALL hold only the files of that run for the same provider.

#### Scenario: Removed relationship
- **WHEN** a relationship is removed in the Data model page and the user generates again
- **THEN** its old file is deleted and the view lists it as removed

### Requirement: Sync keeps current relationship SQL only
When the user syncs or regenerates relationship SQL for a model, the system SHALL write one file per current active relationship and SHALL delete older relationship SQL files of that provider that no longer match any active relationship. Files that still match SHALL remain.

#### Scenario: Relationship removed
- **WHEN** one of three relationships is removed and the user syncs
- **THEN** its SQL file is deleted and the other two files remain

#### Scenario: Relationship columns changed
- **WHEN** a relationship's column pairs change and the user syncs
- **THEN** the old hash-named file is deleted and a new file for the updated pairs is written
