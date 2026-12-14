# app-menu Specification

## Purpose

Names the pages in the top section of the menu, in order, and keeps each page heading the same as its menu title.

## Requirements

### Requirement: Top menu titles
The top section of the menu SHALL list, in order: Home, 1. Simple checks, 2. Catalog connection, 3. Data model, and 4. Model ERD. The Data profiling and Relationships sections SHALL keep their current page titles.

#### Scenario: Menu order
- **WHEN** the user opens the app
- **THEN** the top section shows Home, 1. Simple checks, 2. Catalog connection, 3. Data model, and 4. Model ERD, and the Data profiling section still starts with 3. Data profiling

### Requirement: Page headings match the menu
The heading of each of those pages SHALL be its menu title. Text that points the user to the data model page SHALL say "3. Data model".

#### Scenario: Data model heading
- **WHEN** the user opens the data model page
- **THEN** the page heading is "3. Data model"
