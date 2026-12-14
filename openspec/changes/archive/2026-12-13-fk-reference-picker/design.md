# Design

## Context

Foreign keys live today as three fields on each `data_model_details` row: `is_fk`, `reference_table`, and `reference_column`. They are written by the grid, by bulk fill, and by template import, and are checked in `_foreign_key_error` in `catalog/details.py`. A detail row is matched by `DetailRow.identity`, which is `(database, schema, table, column)` compared with exact case. `ensure_schema` in `catalog/connection.py` creates the tables with `CREATE TABLE IF NOT EXISTS` and has no upgrade step. No SQL generation or analysis code reads the foreign-key fields.

A Streamlit `SelectboxColumn` has one option list for the whole grid column, so a dropdown inside the grid cannot depend on the table chosen in the same row. That is why the picker is a separate panel.

## Goals / Non-Goals

**Goals:**
- Foreign keys can only be picked from active columns of the model, never typed.
- Relationships, including ones made of several columns, are stored in one shape that later relationship SQL can join on.
- Existing catalogs keep working and keep their valid foreign keys.

**Non-Goals:**
- Generating relationship SQL. Pains 4 and 5 leave relationship analysis pending.
- Requiring the reference column to be a key of its table.
- Computing `attribute_pk` inside generated warehouse SQL. The hash only identifies catalog rows.

## Decisions

**`attribute_pk` is a SHA-256 of normalized parts, computed in Python.** The input is `data_model_id`, then the database, schema, table, and column names, all lowercased, with a missing part as an empty string, joined with `\x1f` (the unit separator). A separator avoids `ab`+`c` colliding with `a`+`bc`, and `\x1f` cannot appear in a typed name. One function, `attribute_key(...)` in `catalog/details.py`, is the only place it is computed. Alternative considered: computing it in DuckDB SQL with `sha256()`. That puts the same formula in two places, so it was rejected.

**`attribute_pk` becomes the row identity.** Matching a saved row to the active row now uses `attribute_pk`, so a case-only difference updates the same column instead of adding a second active row. The stored names keep the case of the newest save.

**Relations table.**
```
data_model_relations
  data_model_id      VARCHAR NOT NULL
  relationship_id    VARCHAR NOT NULL   -- uuid4, shared by the pairs of one FK
  pair_order         INTEGER NOT NULL   -- 1, 2, ... within a relationship
  from_attribute_pk  VARCHAR NOT NULL
  to_attribute_pk    VARCHAR NOT NULL
  is_active          BOOLEAN NOT NULL
  load_date          TIMESTAMP NOT NULL -- GMT-6, from now_gmt6()
```
Adding a pair inserts one active row. Removing a pair sets its row inactive with a new `load_date`. A removed middle pair leaves a gap in `pair_order`, which is fine because order is only used for sorting. New module `catalog/relations.py` holds `add_link`, `remove_link`, `list_links` (active pairs joined to active details on both ends, so a pair whose column left the model drops out), and `picker_options`.

**Pair rules are checked in one place.** `add_link` refuses a pair when:
- either end is not an active column of the model;
- both ends are in the same table;
- the pair would join a relationship that links a different table pair;
- the source or target column is already in that relationship;
- the same source and target are already linked in any active relationship.

Each refusal returns a message the page shows. Template import goes through the same function.

**Panel flow, with plain widgets, not a form.** A form would wait for the submit button before rebuilding the column list.
```
Source column     [ sales.items.order_pk2       v ]
Reference table   [ sales.orders                v ]   <- model tables minus sales.items
Reference column  [ pk2                         v ]   <- active columns of sales.orders
Relationship      [ items -> orders (order_pk1 -> pk1)  v ]
                    options: "New relationship" + active relationships
                    from sales.items to sales.orders
[ Add link ]

Links from sales.items.order_pk2
  -> sales.orders.pk2   (with order_pk1 -> pk1)        [ Remove ]
```
All choices come from `list_details` and `list_links` on each run, and every save calls `st.rerun()`, so new tables appear right away.

**The grid derives its foreign-key columns.** `is_fk` is true when the column is the source of at least one active pair. A single read-only `reference` column shows the targets as `db.schema.table.column`, joined with `, ` when there are several. Both are listed in the editor's `disabled` columns and dropped from `EDITABLE` and bulk fill.

**`DetailRow` loses the foreign-key fields.** The template reader returns detail rows plus a list of requested references, each with its row number, source identity, `reference_table`, and `reference_column`. After the details are saved, the page resolves each reference with `resolve_reference_table` (a full path, trailing parts, or a bare name) and calls `add_link` as a new one-pair relationship. A reference that is already linked counts as unchanged. A template row with `is_fk` false never removes existing links, which matches how import keeps values that are left empty.

**Legacy columns stay, set to NULL.** `is_fk`, `reference_table`, and `reference_column` stay in `data_model_details` so the history keeps what was stored. `is_fk` loses its NOT NULL constraint, and new rows write NULL to all three. Alternative considered: dropping the columns. That loses history, which the catalog promises to keep, so it was rejected.

**Upgrade runs inside `ensure_schema`, once.** It checks `information_schema.tables` for `data_model_relations` before creating anything.
1. `ALTER TABLE data_model_details ADD COLUMN IF NOT EXISTS attribute_pk VARCHAR`, then fill every NULL `attribute_pk` from Python.
2. `ALTER COLUMN is_fk DROP NOT NULL`.
3. Only if the relations table did not exist yet: create it, then copy each active detail row with `is_fk` true whose reference resolves to a different table of the same model. Each one becomes its own one-pair relationship.

Because step 3 depends on the table not existing, opening the catalog again copies nothing. Fresh catalogs get the final shape directly.

## Risks / Trade-offs

- [Legacy data may hold two active rows that differ only in case, and after the upgrade they share an `attribute_pk`] → The upgrade keeps the row with the latest `load_date` active and deactivates the others, stamped with the upgrade time.
- [A legacy foreign key that points to its own table, or doesn't resolve, is not copied] → Its old values stay readable in the History expander. The user sets it again through the panel if it is still wanted.
- [MotherDuck catalogs are upgraded the moment the app connects] → The steps only add a column, relax a constraint, and create a table. Nothing is deleted.
- [Tools reading `reference_table` directly from the catalog will see NULL on new rows] → Flagged as breaking in the proposal. The relations table, joined to details on `attribute_pk`, replaces it.
