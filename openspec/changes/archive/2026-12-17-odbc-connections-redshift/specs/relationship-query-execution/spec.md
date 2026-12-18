# Spec Delta

## ADDED Requirements

### Requirement: Relationship query through a chosen ODBC connection
The Relationships Query generated SQL view SHALL let the user pick an active catalog ODBC connection matching the model provider. Result CSVs SHALL be stored under that connection’s relationships folder. Pending detection SHALL be per connection. The same per-file timeout rules as data-profile query execution SHALL apply.

#### Scenario: Relationship CSV per connection
- **WHEN** the user runs relationship SQL on connection `prod`
- **THEN** the CSV is written under that connection’s `relationships_odbc` folder for the model
