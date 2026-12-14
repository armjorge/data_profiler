# simple-checks Specification

## Purpose

Lets a user get the three basic integrity counts for one table and its keys as compiled SQL, without a saved model and without retyping the query.

## Requirements

### Requirement: Compile simple checks from a table and keys
Given a table, one or more key columns, and a language, the system SHALL compile one SQL statement that returns the rows `Total rows`, `Unique rows`, and `a given pks` in the columns `metric_name` and `metric_value`, in that order.

#### Scenario: Two keys on Snowflake
- **WHEN** the user enters table `db.sch.orders`, keys `at1` and `at2`, and language `snowflake`
- **THEN** the app shows one statement whose result has three rows: `Total rows` as `COUNT(*)`, `Unique rows` as the count of `SELECT DISTINCT *`, and `a given pks` as the count of `SELECT DISTINCT at1, at2`

### Requirement: Simple checks need a table and at least one key
The system SHALL NOT compile simple checks until a table and at least one key column are given, and SHALL say which input is missing.

#### Scenario: No key entered
- **WHEN** the user enters a table and no key
- **THEN** no SQL is shown and the app asks for at least one key

### Requirement: Simple checks language is chosen in the view
Because case 1 has no model, the user SHALL choose the language in the view from the languages that can generate SQL.

#### Scenario: Language choices
- **WHEN** the user opens the simple-checks view
- **THEN** the language choices are Snowflake and DuckDB

### Requirement: Simple checks SQL can be copied or downloaded
The system SHALL show the compiled SQL and SHALL let the user copy it or download it as a `.sql` file.

#### Scenario: Download
- **WHEN** the user downloads the compiled simple checks
- **THEN** the file contains exactly the SQL shown in the view
