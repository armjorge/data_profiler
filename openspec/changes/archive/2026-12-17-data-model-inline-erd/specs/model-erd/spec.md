# Spec Delta

## ADDED Requirements

### Requirement: Dedicated ERD page remains alongside Data model preview
The 4. Model ERD page SHALL continue to show the selected model's diagram. The Data model page MAY embed the same Mermaid rendering for its filtered subset; that embed SHALL NOT replace or remove the dedicated page.

#### Scenario: Both surfaces available
- **WHEN** a model has active columns
- **THEN** the user can open 4. Model ERD for the full diagram and still see a filtered preview on 3. Data model before Relationships
