# catalog-connection Specification

## Purpose

Lets the user decide where the data-model catalog lives, a local DuckDB file or a MotherDuck database, and keep that choice across sessions.

## Requirements

### Requirement: Catalog connection has its own view
The app SHALL have a connection view where the user chooses whether the catalog is a local DuckDB database or a MotherDuck remote database.

#### Scenario: Choose MotherDuck
- **WHEN** the user picks MotherDuck in the connection view and the connection succeeds
- **THEN** the model views read and write the catalog in MotherDuck

#### Scenario: Choose local
- **WHEN** the user picks a local DuckDB file
- **THEN** the model views read and write the catalog in that file

### Requirement: Persistent connection comes from duckdburl
The system SHALL read a `duckdburl` value from the `.env` file or the environment. When it is set, the catalog SHALL connect to it on start without asking.

#### Scenario: duckdburl set to MotherDuck
- **WHEN** `duckdburl` is `md:db_modeling` and a MotherDuck token is available
- **THEN** the app starts connected to that MotherDuck database

#### Scenario: duckdburl set to a file
- **WHEN** `duckdburl` is a path to a `.duckdb` file
- **THEN** the app starts connected to that local file

### Requirement: Session-only choice explains how to persist it
When the user picks a connection in the view and `duckdburl` is not set, the system SHALL use it for the session and SHALL show the exact `.env` line or terminal variable to make it persistent.

#### Scenario: Remember the choice
- **WHEN** the user connects to `md:db_modeling` from the view without `duckdburl` set
- **THEN** the app shows `duckdburl=md:db_modeling` and the token variable to add to `.env`

### Requirement: Secrets stay out of the screen and the files
The system SHALL NOT display a MotherDuck token or write it to any file under `./output/`.

#### Scenario: Connection view with a token
- **WHEN** the app is connected to MotherDuck with a token
- **THEN** the connection view shows the database name and that a token is present, never the token value

### Requirement: Catalog tables are created when missing
On a successful connection the system SHALL create `db_modeling.schema_modeling.data_model_name` and `db_modeling.schema_modeling.data_model_details` if they do not exist, and SHALL leave existing data unchanged.

#### Scenario: Empty database
- **WHEN** the app connects to a database without the catalog tables
- **THEN** both tables exist afterwards and are empty

#### Scenario: Existing catalog
- **WHEN** the app connects to a database that already has the catalog tables with rows
- **THEN** no row is changed or removed

### Requirement: Failed connection is reported
When the connection fails, the system SHALL show the reason and SHALL keep the model views disabled until a connection succeeds.

#### Scenario: Missing token
- **WHEN** the user picks MotherDuck and no token is available
- **THEN** the app says a MotherDuck token is required and the model views stay disabled
