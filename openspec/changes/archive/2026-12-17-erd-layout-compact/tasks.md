# Tasks

## 1. Render compact attributes and direction

- [x] 1.1 Extend `render_erd` with `direction` (default `LR`) and `show_types` (default `False`), emit `direction …` after `erDiagram`, and verify unit tests cover LR/TB text and types-off attribute lines
- [x] 1.2 Fold `nulls_pk` / `duplicates` / `valid_pk` into PK attribute comments with `!`/`+` marks, keep a single `rows` metric, remove the old separate quality metric rows, and verify profiled-table tests assert the new shape
- [x] 1.3 Run `pytest tests/test_erd.py -q` and verify it passes

## 2. Mermaid 12 + ELK spacing

- [x] 2.1 Point `MERMAID_URL` at Mermaid 12 and configure ELK plus `er` node/rank spacing in `mermaid_html` initialize (and frontmatter if needed), and verify generated HTML references Mermaid 12 and includes the layout/spacing settings
- [x] 2.2 Confirm theme and SVG/PNG download script still appear in `mermaid_html` output via existing toolbar/theme tests

## 3. UI controls

- [x] 3.1 Add shared layout-direction and Show types controls on `Model_ERD.py` (alongside Theme), pass them into `render_erd`, and verify AppTest or code panel shows `direction LR` by default and types absent until toggled
- [x] 3.2 Mirror the same controls on the Data model ERD preview with shared session keys, and verify the preview Mermaid text follows the same direction and types settings

## 4. Smoke

- [x] 4.1 Manually or via AppTest: multi-table model with LR + keys-only + quality on PK lines; toggle TB and Show types; confirm Bright/Dark and SVG/PNG still work
