# Design

## Context

`app/Home.py` sets the menu titles. The top section is Home, 1. Simple checks, 2. Catalog connection, 2. Data model, and Model ERD. `setup_page` repeats those titles as headings. The overview, the README, and three pages say "2. Data model".

The Relationships panel in `app/pages/2_Data_model.py` filters `list_links` to the selected source column. A caption prints `Links from {source.label}`, and each row prints `-> {target.label}`, plus `(with other pairs)` when the relationship has more than one pair. `Link.label` is already `<source full path>.<column> -> <target full path>.<column>`.

## Goals / Non-Goals

**Goals:**
- The top menu and the matching headings use 3. Data model and 4. Model ERD.
- Each listed link shows both tables.

**Non-Goals:**
- No renaming of page files or URL paths.
- No change to how a link is added, removed, or stored.
- No renumbering of the Data profiling or Relationships sections. Those stay 3, 4, and 5 under their own headings, so "3. Data model" and "3. Data profiling" both exist, in different sections.
- The overview line that says pages are numbered like `pains/` is adjusted, because 3. Data model still comes from `pains/2`.

## Decisions

### Titles only
Change the `title=` in `Home.py` and the `setup_page(...)` calls. Leave `url_path` values and file names. Search the repo for the old titles and update user-facing text, including "Set them in 2. Data model".

### One line per pair, grouped by relationship
Replace the caption and the `-> target` rows. Group the selected column's links by `relationship_id`. For each group, write a heading `<source table full path> → <target table full path>`, then one line per pair using `link.label` (both columns, full paths). A one-pair relationship still gets the heading, so every relation names its two tables the same way. Drop the `(with ...)` suffix. The Remove button stays on each pair line.

Using `link.label` was chosen because it already has both sides. A table-only line would hide which columns join.

## Risks / Trade-offs

- **Repeated numbers.** The top section and the two categories both use 3 and 4. → They sit under different section headings, which is what was asked.
- **`model-erd` not archived.** Its spec still says "Model ERD" after "2. Data model". → A task updates that sentence before `model-erd` is archived.
