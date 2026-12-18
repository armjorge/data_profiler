# Design

## Context

See proposal.md for motivation. Today `render_erd` always emits `TYPE name PK/FK "comment"`, appends separate `metric …` rows from `TableProfileMetrics.attribute_lines()`, and the Mermaid iframe loads `mermaid@11` with no `direction` and default TB packing. Theme and downloads already live in `mermaid_html`.

## Goals / Non-Goals

**Goals:**

- Session-shared TB/LR control; default LR
- Denser layout via Mermaid 12 + ELK and raised `er.nodeSpacing` / `er.rankSpacing` (or equivalent)
- `show_types: bool = False` on `render_erd` and a Show types toggle on both ERD surfaces
- Attach nulls/duplicates/valid_pk to PK attribute comments (keep `!` / `+` coloring); keep one `rows` metric row

**Non-Goals:**

- Compact / shortened relationship edge labels (separate change)
- Pan/zoom chrome
- Changing analysis CSV contracts or profile report generation
- Per-table manual node placement

## Decisions

### 1. Default direction LR; shared session key `erd_direction`

- UI labels: Top–Bottom → `TB`, Left–Right → `LR`
- Emit `direction LR` (or `TB`) as the first statement after `erDiagram`
- Shared across Model ERD and Data model preview like `erd_theme`
- Alternatives: default TB — rejected; per-page keys — rejected for consistency

### 2. Mermaid 12 CDN + ELK in initialize / frontmatter

- Bump `MERMAID_URL` to `mermaid@12` ESM build
- Pass `layout: "elk"` (initialize and/or YAML frontmatter in the diagram text) plus `er: { nodeSpacing, rankSpacing }` tuned for multi-entity diagrams (start ~`nodeSpacing: 80`, `rankSpacing: 60`; adjust after smoke)
- Alternatives: stay on v11 + `@mermaid-js/layout-elk` plugin — heavier; spacing-only without ELK — weaker packing

### 3. Types optional via `show_types`

- `_attribute(row, flags, *, show_types)` omits `_type(...)` when false
- Placeholder type token for Mermaid when types off: Mermaid attribute grammar normally wants `type name`; if bare `name PK` fails parse, emit a neutral token such as `col` or `_` that is not shown as a real warehouse type — verify in apply and document the chosen form in tests
- UI: `st.toggle("Show types", value=False)` with session key; shared optional

### 4. Quality on PK lines; drop separate nulls/duplicates/valid metric rows

- For each `is_pk` column, append a compact comment segment built from profile metrics, e.g. `! 3% nulls; + valid; ! dup 20%` (exact wording kept short), preserving `WARN_MARK` / `OK_MARK` prefixes so existing SVG text coloring still works
- Table-level duplicates attach to every PK column of that table (same signal users care about on keys)
- If a profiled table has no PK columns, fall back to a single `metric quality "…"` row so the signal is not lost
- `rows` remains one `metric rows "N"` line at the end of the entity
- Remove `nulls_pk` / `duplicates` / `valid_pk` from `attribute_lines()` (or replace that helper)

## Risks / Trade-offs

- [Mermaid rejects attributes without a type token] → Mitigate with a neutral placeholder type verified in unit tests
- [Mermaid 12 CDN / ELK regression on erDiagram] → Smoke Model ERD; keep theme and PNG path; pin `@12` major
- [Composite PK repeats quality text on each PK column] → Acceptable duplication; shorter than four metric rows
- [Long quality comments widen boxes] → Keep marks terse; keys-only still reduces height most

## Migration Plan

- Display-only: existing `.mmd` files regenerate on next page view / save
- Rollback: revert CDN to `@11`, remove direction/types toggles, restore separate metric rows

## Open Questions

- None blocking; placeholder type token if required is decided during apply by a failing/passing Mermaid-shaped unit string check.
