# Tasks

## 1. Theme-aware Mermaid HTML

- [x] 1.1 Update `mermaid_html` so Bright (`default`) and Dark (`dark`) set iframe body/toolbar colors and PNG canvas `fillStyle` (light vs dark), and verify unit tests assert theme string, dark fill, and bright fill appear in the generated HTML when `downloads=True`
- [x] 1.2 Extend `tests/test_erd.py` coverage for theme defaults and download script colors, and verify `pytest tests/test_erd.py -q` passes

## 2. UI controls

- [x] 2.1 Add shared `erd_theme` session default from Streamlit theme plus a Bright/Dark control on `Model_ERD.py`, pass the mapped Mermaid theme into `mermaid_html` with downloads, and verify AppTest or manual check that selecting Dark embeds `theme: "dark"` in the iframe HTML
- [x] 2.2 Add the same Bright/Dark control on the Data model ERD preview in `2_Data_model.py` using the shared session key (no download toolbar), and verify the preview iframe HTML reflects the chosen theme

## 3. Smoke

- [x] 3.1 Manually or via AppTest: toggle Bright/Dark on Model ERD, confirm display changes and SVG/PNG toolbar still works; confirm Data model preview follows the same session choice
