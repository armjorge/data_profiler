# Proposal

## Why

On the Data model page, foreign keys are typed as free text in `reference_table` and `reference_column`, in the grid and in "Fill in bulk". A typo or a table from outside the model is caught only on save. Text references can also be ambiguous (`customers` vs `sales.customers`), and the detail row can hold only one reference per column, with no way to express a foreign key made of several columns. Setting a relationship should be a pick from what the model already has, and stored in a form the pending relationship analysis (pains 4 and 5) can use directly.

## What Changes

- Every detail row gets an `attribute_pk`: a hash of the model and the column's database, schema, table, and column name. It is the same for every history version of that column.
- New catalog table `db_modeling.schema_modeling.data_model_relations`. One row links one source `attribute_pk` to one target `attribute_pk`. Rows that belong together share a `relationship_id` and keep their pair order, so a foreign key made of several columns is one relationship. Relations keep history through `is_active` and `load_date`, like details.
- A "Set relationship" panel on the Data model page. The user picks one source column. The reference table choices are the model's active tables except the source column's own table. The reference column choices are the active columns of the picked table. The user starts a new relationship or adds the pair to an existing relationship between the same two tables. A link can be removed.
- The grid shows `is_fk` and the reference of each column as read-only values worked out from active relationships. "Fill in bulk" no longer offers them.
- Template import keeps the `is_fk`, `reference_table`, and `reference_column` headers and turns a filled reference into a one-pair relationship, under the same rules as the panel.
- **BREAKING** for anyone reading the catalog tables directly: new detail rows no longer store `is_fk`, `reference_table`, or `reference_column`; those columns hold NULL from now on. Opening an existing catalog adds `attribute_pk`, creates the relations table, and copies active, valid foreign keys into relationships.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-model-catalog`: adds attribute keys, stored relationships with history, the relationship picker, and the upgrade of existing catalogs. Changes the detail fields, the foreign-key rule (now applied to relationships, and a relationship can't target the source column's own table), the details grid, and bulk fill.

## Impact

- `src/data_profiler/catalog/connection.py`: schema creation and upgrade of existing catalogs.
- `src/data_profiler/catalog/details.py`: `attribute_pk`; foreign-key fields leave `DetailRow` and the save path.
- New `src/data_profiler/catalog/relations.py`: save, list, and remove relationships; picker options.
- `src/data_profiler/catalog/template.py`: imported references become relationships.
- `app/pages/2_Data_model.py`: the panel, the read-only grid columns, and bulk fill.
- Tests in `tests/test_catalog.py` and `tests/test_end_to_end.py`; `README.md` pages table.
- SQL generation and the other pages are unchanged. They use `is_pk` only.
- `pains/2-set-a-model.md` still lists `is_fk`, `reference_table`, and `reference_column` as stored fields. That file belongs to the user and is not edited by this change.
