# Spec Delta

## ADDED Requirements

### Requirement: A link line names both tables
For the selected source column, the Relationships panel SHALL list each active link as `<source table>.<column> → <target table>.<column>`, using each table's full path. It SHALL NOT show a "Links from" caption that names only the source. Links that share a `relationship_id` SHALL be listed together under a heading of the two tables, `<source table> → <target table>`.

#### Scenario: Three links from one column
- **WHEN** `mkt_campaigns.campaign_id` is linked to `mkt_touchpoint.lead_id`, `mkt_touchpoint.campaign_id`, and `mkt_lead.source_campaign_id`, and the user selects `mkt_campaigns.campaign_id`
- **THEN** the panel shows three lines, each starting with `CRM_DATA_ANALYSIS.src_data.mkt_campaigns.campaign_id →` and ending with that link's target column

#### Scenario: Two columns in one relationship
- **WHEN** one relationship links `sales.items.order_pk1` to `sales.orders.pk1` and `sales.items.order_pk2` to `sales.orders.pk2`, and the user selects `sales.items.order_pk1`
- **THEN** the two pairs are under the heading `sales.items → sales.orders`, and each pair line names both columns
