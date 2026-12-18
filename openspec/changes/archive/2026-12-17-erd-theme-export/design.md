# Design

## Context

See proposal.md for motivation. Today `Model_ERD.py` and the Data model inline preview set `theme = "dark" if st.context.theme.type == "dark" else "default"` and pass it to `mermaid_html`. Mermaid initializes with that theme. When `downloads=True`, PNG export fills the canvas with hardcoded `#ffffff` before drawing the SVG, so a dark Mermaid diagram still exports on a white rectangle. SVG export clones the rendered SVG as-is.

## Goals / Non-Goals

**Goals:**

- Explicit Bright / Dark control on Model ERD and the Data model ERD preview
- One chosen theme drives Mermaid initialize, iframe chrome, and SVG/PNG export
- PNG background matches Bright (light) vs Dark
- Preserve existing SVG/PNG toolbar, filters, keys-only, and `.mmd` behavior

**Non-Goals:**

- Custom Mermaid themes beyond Bright/Dark (no forest/neutral/user CSS themes)
- Persisting theme preference across browser sessions or users
- Server-side image rendering or new dependencies
- Changing quality-score warn/ok colors unless they become unreadable on dark (keep current red/green fills)

## Decisions

### 1. Labels Bright / Dark map to Mermaid `default` / `dark`

- Bright → Mermaid theme `default`; Dark → Mermaid theme `dark`
- Alternatives: use Mermaid names in the UI (`default`/`dark`) — rejected as less clear; add `neutral`/`forest` — out of scope

### 2. Session-scoped radio or segmented control next to Keys only

- Store choice in `st.session_state` (separate keys for Model ERD vs Data model preview, or one shared key — prefer **shared** `erd_theme` so switching pages keeps the choice)
- Default: seed from `st.context.theme.type` on first visit only (`setdefault`)
- Alternatives: always force Bright — rejected; follow Streamlit with no override — status quo

### 3. Theme-aware PNG canvas and iframe body

- Extend `mermaid_html` so the theme argument also sets:
  - `body` / `#downloads` background and text color for the iframe shell
  - PNG `fillStyle` to a light color for Bright (e.g. `#ffffff`) and a dark color for Dark (e.g. `#1e1e1e` or Mermaid dark background)
- SVG remains a clone of the rendered SVG (already themed by Mermaid)
- Alternatives: strip PNG fill and rely on transparency — rejected because many viewers show transparent as black/checkerboard

### 4. Data model preview gets the control but not download buttons

- Preview already lacks `downloads=True`; only add the theme picker for display consistency
- Model ERD remains the place for SVG/PNG export with the chosen theme

## Risks / Trade-offs

- [PNG dark fill vs Mermaid dark palette mismatch] → Mitigate by picking a fill close to Mermaid dark’s page background; tweak once visually
- [Warn/ok text colors on dark] → Keep current fills; revisit only if contrast fails in smoke
- [Shared session key surprises across pages] → Acceptable; document in caption; can split keys later without spec change

## Migration Plan

- No data migration. Users see a Bright/Dark control; default matches previous Streamlit-driven behavior until they change it.
- Rollback: remove the control and restore `st.context.theme` only; revert PNG fill to white.

## Open Questions

- None; shared vs per-page session key is decided as shared `erd_theme`.
