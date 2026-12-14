# Tasks

## 1. Menu titles

- [x] 1.1 In `app/Home.py`, title the data model page "3. Data model" and the ERD page "4. Model ERD". Set the same headings in `setup_page` on those two pages. Update "2. Data model" in `app/pages/Model_ERD.py`, `app/pages/3_Relationships.py`, and `app/pages/5_Relationships_profile_analysis.py` to "3. Data model". Verify with an AppTest that the Home page lists those titles in order and raises no exception.
- [x] 1.2 Update `app/overview.py` and the README pages table to the new titles, and stop the overview from saying every page number matches `pains/`. Verify by reading both files.
- [x] 1.3 In `openspec/changes/model-erd/specs/model-erd/spec.md`, change the menu sentence so the page is "4. Model ERD" after "3. Data model". Verify the file no longer says the title is "Model ERD" placed after "2. Data model".

## 2. Relationship lines

- [x] 2.1 In `app/pages/2_Data_model.py`, group the selected column's links by `relationship_id`. For each group, show the heading `<source table> → <target table>` and one line per pair from `link.label`, with its Remove button. Remove the "Links from" caption and the "(with ...)" suffix. Verify with an AppTest: three one-pair links from one column each show both full paths, and a two-pair relationship shows one table heading and two column lines.

## 3. Check

- [x] 3.1 Run `uv run pytest`. All tests pass.
- [x] 3.2 In the running app, confirm the menu titles and, on 3. Data model, that each link line shows both tables.

## Workflow follow-up

- Archive `model-erd` after task 1.3, so its main spec is created with the new menu title.
