# Spec Delta

## ADDED Requirements

### Requirement: Diagram ODBC connection
The 4. Model ERD page and the Data model ERD preview SHALL offer a control to choose which active ODBC connection (matching the model provider) supplies profile metrics and relationship cardinality for the diagram. Results SHALL be read from that connection’s output folders. When no results exist for the chosen connection, the page SHALL note that.

#### Scenario: Switch diagram connection
- **WHEN** the user selects connection `prod` on Model ERD and `prod` has a profile report
- **THEN** entity quality marks come from that connection’s results

#### Scenario: No results for connection
- **WHEN** the chosen connection has no profile CSVs yet
- **THEN** the page notes tables are not profiled for that connection
