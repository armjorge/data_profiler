# Spec Delta

## ADDED Requirements

### Requirement: Pending profile SQL by default
A data-profile SQL file SHALL count as pending when it has no result CSV with the same base name, or when its SQL file is newer than that CSV. The Query generated SQL view SHALL select the pending files by default and SHALL offer a Run all option that selects every listed file of the mode.

#### Scenario: New file never run
- **WHEN** `snowflake_safe_aaa.sql` has no matching CSV
- **THEN** it is pending and is selected by default

#### Scenario: SQL newer than CSV
- **WHEN** `snowflake_safe_bbb.sql` was rewritten after its CSV was saved
- **THEN** it is pending and is selected by default

#### Scenario: Run all
- **WHEN** two of three files are pending and the user chooses Run all
- **THEN** all three files are selected to run

## MODIFIED Requirements

### Requirement: Offer to run generated SQL
For a selected model and mode, the system SHALL list the data-profile SQL files of that mode and SHALL let the user run the pending subset by default or every file when Run all is chosen, or a manually chosen subset.

#### Scenario: Run all safe files
- **WHEN** the user selects model `sales`, mode safe, and runs all
- **THEN** every `snowflake_safe_*.sql` file of `sales` is executed

#### Scenario: Default is pending only
- **WHEN** the user opens the view with two pending files and one up-to-date file
- **THEN** only the two pending files are selected until the user changes the selection or chooses Run all
