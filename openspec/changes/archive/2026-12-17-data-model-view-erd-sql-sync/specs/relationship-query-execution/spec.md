# Spec Delta

## ADDED Requirements

### Requirement: Pending relationship SQL by default
A relationship SQL file SHALL count as pending when it has no result CSV with the same base name under `relationships_odbc/`, or when its SQL file is newer than that CSV. The Relationships Query generated SQL view SHALL select the pending files by default and SHALL offer a Run all option that selects every listed relationship SQL file.

#### Scenario: New relationship never run
- **WHEN** `duckdb_relationship_aaa.sql` has no matching CSV
- **THEN** it is pending and is selected by default

#### Scenario: Regenerated after model change
- **WHEN** a relationship SQL file was rewritten after its CSV was saved
- **THEN** it is pending and is selected by default

#### Scenario: Run all relationships
- **WHEN** one of three files is pending and the user chooses Run all
- **THEN** all three files are selected to run

## MODIFIED Requirements

### Requirement: Run relationship SQL files
In the Relationships category, the 4. Query generated SQL view SHALL list the relationship SQL files of the selected model and SHALL let the user run the pending subset by default or every file when Run all is chosen, or a manually chosen subset, through the ODBC connection configured for the model's provider.

#### Scenario: Run all files
- **WHEN** the model has three relationship SQL files and the user runs them
- **THEN** the three files are executed through the provider's ODBC connection

#### Scenario: No files yet
- **WHEN** the model has no relationship SQL files
- **THEN** the view says to generate them in 3. Relationships first

#### Scenario: Default is pending only
- **WHEN** the user opens the view with one pending file and two up-to-date files
- **THEN** only the pending file is selected until the user changes the selection or chooses Run all
