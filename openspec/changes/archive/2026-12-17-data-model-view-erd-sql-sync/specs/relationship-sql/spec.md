# Spec Delta

## ADDED Requirements

### Requirement: Sync keeps current relationship SQL only
When the user syncs or regenerates relationship SQL for a model, the system SHALL write one file per current active relationship and SHALL delete older relationship SQL files of that provider that no longer match any active relationship. Files that still match SHALL remain.

#### Scenario: Relationship removed
- **WHEN** one of three relationships is removed and the user syncs
- **THEN** its SQL file is deleted and the other two files remain

#### Scenario: Relationship columns changed
- **WHEN** a relationship's column pairs change and the user syncs
- **THEN** the old hash-named file is deleted and a new file for the updated pairs is written
