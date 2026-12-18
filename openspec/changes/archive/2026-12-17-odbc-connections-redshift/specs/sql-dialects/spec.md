# Spec Delta

## MODIFIED Requirements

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

### Requirement: Unsupported language is refused
When the language cannot generate SQL yet, the system SHALL refuse to generate and SHALL name the language and the languages that are supported. It SHALL write no file.

#### Scenario: PostgreSQL model
- **WHEN** the user generates SQL for a model whose `sql_provider` is `postgresql`
- **THEN** the app shows that PostgreSQL cannot generate SQL yet, lists the supported languages including Redshift, and writes no file
