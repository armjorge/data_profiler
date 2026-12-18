# Spec Delta

## ADDED Requirements

### Requirement: Sync keeps current profile SQL only
When the user syncs or regenerates data-profile SQL for a model and mode, the system SHALL write the SQL files for the model's current active tables and SHALL delete any older profile SQL files of that same provider and mode that no longer match the current batches. Files that still match the current model SHALL remain.

#### Scenario: Table removed from the model
- **WHEN** table `returns` leaves the model and the user syncs safe mode
- **THEN** any safe SQL file that existed only for batches that included `returns` is deleted, and the remaining safe files cover only the tables still active

#### Scenario: Unchanged model
- **WHEN** the user syncs the same model and mode twice with no table or key changes
- **THEN** the folder still holds the same current file names for that provider and mode, and no extra stale files remain
