# Tasks

## 1. Attribute key

- [x] 1.1 Add `attribute_key(data_model_id, database, schema, table, column)` to `catalog/details.py`: lowercase each part, use an empty string for a missing part, join with `\x1f`, and take the SHA-256 hex digest. Verify with tests in `tests/test_catalog.py` that the key is the same for every version of a column, different across models, the same across case, and different for `ab`+`c` versus `a`+`bc`.
- [x] 1.2 Store `attribute_pk` on every detail row and match the active row by it in `save_details`. Remove `is_fk`, `reference_table`, and `reference_column` from `DetailRow` and the save path, and write NULL to those columns. Update the existing catalog tests that set foreign keys on `DetailRow`. Verify with a test that importing `SALES.ORDERS.CUSTOMER_ID` over `sales.orders.customer_id` leaves one active row, and that `uv run pytest tests/test_catalog.py` passes.

## 2. Schema and upgrade

- [x] 2.1 In `ensure_schema`, create `data_model_details` with `attribute_pk` and a nullable `is_fk`, and create `data_model_relations` with the columns in `design.md`. Verify that `test_connect_creates_catalog_tables` checks both tables.
- [x] 2.2 Add the upgrade path from `design.md`: add and fill `attribute_pk`, drop NOT NULL on `is_fk`, settle active rows that differ only in case, and, only when the relations table is new, copy valid legacy foreign keys into one-pair relationships. Verify with a test that builds a catalog with the old `CREATE TABLE`, opens it twice, and finds one relationship for a valid foreign key, none for a self-reference or an unresolved one, and no duplicates after the second open.

## 3. Relationships

- [x] 3.1 Create `catalog/relations.py` with `add_link`, `remove_link`, and `list_links`. Use history rows with `now_gmt6()`, a new `relationship_id` per new relationship, and the next `pair_order` when adding to an existing one. Verify with tests: a one-pair link; a two-pair link with `pair_order` 1 and 2; a column with two separate relationships; removal leaves the row inactive; a link whose target left the model is not listed.
- [x] 3.2 Enforce the pair rules in `add_link`: both ends are active columns of the model, the tables differ, one table pair per relationship, no column repeated within a relationship, and no duplicate active link. Each refusal returns a message. Verify with one test per rule that checks the message.
- [x] 3.3 Add `picker_options` to return, for one source column, the model's active tables except the source column's own table, each with its active columns in model order, plus the active relationships between the source table and each candidate table. Verify with a test that the own table and other models' tables are excluded.

## 4. Template import

- [x] 4.1 Make `read_template` return the requested references (row number, source, `reference_table`, `reference_column`) next to the detail rows. After the details are saved, resolve each reference and call `add_link` as a new one-pair relationship. An already linked pair counts as unchanged, and `is_fk` false never removes links. Verify with tests for a valid reference, a missing column, a self-reference, and a re-import that adds nothing.

## 5. Data model page

- [x] 5.1 In `app/pages/2_Data_model.py`, show `is_fk` and a single `reference` column worked out from `list_links`, both read-only, and drop them from the save diff and from bulk fill. Verify on the running page that those cells can't be edited, that bulk fill offers only `column_description`, `column_type`, and `is_pk`, and that editing a description still saves.
- [x] 5.2 Add the "Set relationship" panel as shown in `design.md`: source column, then reference table (own table excluded), then reference column, then a relationship choice (new, or an existing one between the same two tables), then "Add link". Below it, list the source column's links, each with a Remove button. Show refusals as errors and rerun after a save. Verify on the running page that changing the table changes the column choices and that the source column's own table is never offered.
- [x] 5.3 Update the Data model row of the `README.md` pages table to mention relationships. Verify that the row reads correctly.

## 6. End-to-end check

- [x] 6.1 Extend `tests/test_end_to_end.py`, picking widgets by label rather than index:
  - In the sample model, link `sales.items.id` to `sales.orders` / `pk1`, then add `sales.items.name` to `sales.orders` / `pk2` in the same relationship. Assert that one relationship has two pairs.
  - Assert that `sales.items` is not a reference table choice for an `items` column.
  - Remove one link and assert that it is inactive.

  Verify that `uv run pytest` passes in full.
