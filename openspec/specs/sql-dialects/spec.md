# sql-dialects Specification

## Purpose

Defines which SQL languages the app can generate code for, how the language is chosen, and what happens when a language cannot generate SQL yet.

## Requirements

### Requirement: Snowflake and DuckDB generate SQL
The system SHALL generate SQL in the Snowflake, DuckDB, and Redshift languages. Every generated statement SHALL use the syntax of the language it was generated for.

#### Scenario: Snowflake model
- **WHEN** SQL is generated for a model whose `sql_provider` is `snowflake`
- **THEN** every statement uses Snowflake syntax

#### Scenario: DuckDB model
- **WHEN** SQL is generated for a model whose `sql_provider` is `duckdb`
- **THEN** every statement uses DuckDB syntax and also runs on MotherDuck

#### Scenario: Redshift model
- **WHEN** SQL is generated for a model whose `sql_provider` is `redshift`
- **THEN** every statement uses Redshift syntax

### Requirement: Language comes from the model
For cases 3, 4, and 5 the system SHALL take the SQL language from the selected model's `sql_provider`. It SHALL NOT ask for the language again in those views.

#### Scenario: Profiling a model
- **WHEN** the user generates data-profile SQL for a model whose provider is `duckdb`
- **THEN** the files are DuckDB SQL without the user choosing the language again

### Requirement: Unsupported language is refused
When the language cannot generate SQL yet, the system SHALL refuse to generate and SHALL name the language and the languages that are supported. It SHALL write no file.

#### Scenario: PostgreSQL model
- **WHEN** the user generates SQL for a model whose `sql_provider` is `postgresql`
- **THEN** the app shows that PostgreSQL cannot generate SQL yet, lists the supported languages including Redshift, and writes no file

### Requirement: Identifiers are quoted for the language
The system SHALL quote table and column names using the quoting rules of the target language, so names with spaces, mixed case, or reserved words produce valid SQL.

#### Scenario: Reserved word as column name
- **WHEN** a primary-key column is named `order`
- **THEN** the generated SQL quotes it and the statement parses in the target language
