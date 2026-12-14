# Proposal

## Why

The top of the menu numbers two pages as 2, and Model ERD has no number. The user wants that block to read 1, 2, 3, 4. On 3. Data model, the relationship list hides the source table: a caption says "Links from `mkt_campaigns.campaign_id`" and each line is only the target, such as `→ mkt_touchpoint.lead_id`. The two tables of a relation should both be on the line.

## What Changes

- Menu and page titles in the top section become: Home, 1. Simple checks, 2. Catalog connection, 3. Data model, 4. Model ERD. The Data profiling and Relationships sections keep the titles they have.
- Sentences that send the user to the data model page say "3. Data model". Home, the overview, and the README use the new titles.
- Page files and URL paths stay as they are.
- In the Relationships panel, each link of the selected source column is one line with both sides: `<source table>.<column> → <target table>.<column>`, full paths. The "Links from ..." caption goes away. Pairs that share a relationship stay together under a heading that names the two tables.

## Capabilities

### New Capabilities

- `app-menu`: the titles of the top menu section and the page headings that match them.

### Modified Capabilities

- `data-model-catalog`: how an existing link is shown. Adding, removing, and the storage rules do not change.

## Impact

- `app/Home.py`, `app/overview.py`, `app/pages/2_Data_model.py`, `app/pages/Model_ERD.py`, the two Relationships pages that mention "2. Data model", and `README.md`.
- `model-erd` is complete and not archived. Its spec still says the menu title is "Model ERD", after "2. Data model". Update that sentence before archiving `model-erd`, so the archived spec is born with "4. Model ERD". This change does not edit that spec itself; a task does, because the main `model-erd` spec does not exist yet and a modify delta could not be archived.
