# Spec Delta

## ADDED Requirements

### Requirement: Inline ERD before relationships
The Data model view SHALL show a Mermaid ERD of the currently filtered tables and columns immediately before the Relationships section. The diagram SHALL include the visible columns of those tables and SHALL draw an active relationship only when both of its tables appear in the filtered view. When the filter leaves no visible columns, the preview SHALL say so and draw nothing.

#### Scenario: Filtered preview
- **WHEN** the filter shows only `pub_fact` and `pub_dim`, and an active link connects them
- **THEN** the preview draws those two tables with their visible columns and that link, and does not draw tables outside the filter

#### Scenario: Link with one end hidden
- **WHEN** `pub_fact` is linked to `sales.orders` and the filter shows only `pub_fact`
- **THEN** the preview shows `pub_fact` without that link

#### Scenario: Empty filter result
- **WHEN** the filter matches no columns
- **THEN** the preview says there is nothing to draw and does not render a diagram

### Requirement: Inline ERD helps relationship editing
The inline ERD SHALL update when the filter or the model's active relationships change on the page, so the user can add or remove links without leaving the Data model view. The separate Model ERD page SHALL remain available for the full model.

#### Scenario: New link appears in the preview
- **WHEN** the user adds a link between two tables that are both visible in the filter
- **THEN** the next view of the page shows that link on the inline ERD

#### Scenario: Dedicated page still exists
- **WHEN** the user opens 4. Model ERD
- **THEN** that page still shows the model's ERD as before
