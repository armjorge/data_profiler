"""Model ERD: a Mermaid erDiagram from the catalog and the relationship results.

Cardinality is strict and comes from the raw per-key counts of each relationship:
the left (t1) end allows zero when a key is only in t2 and is many when a matching
key repeats in t1; the right (t2) end mirrors that. Columns on both ends of a drawn
relationship are flagged FK on the diagram.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Collection, Mapping, Sequence

import pandas as pd

from data_profiler.analysis import format_pct
from data_profiler.catalog.details import DetailRow
from data_profiler.profiling import model_folder
from data_profiler.relationships import Relationship
from data_profiler.tables import TableRef

ERD_DIR = "erd"
MERMAID_URL = "https://cdn.jsdelivr.net/npm/mermaid@12/dist/mermaid.esm.min.mjs"

PROFILED = "profiled"
NOT_PROFILED = "not profiled"
NO_MATCH = "0% match"

ERD_THEME_KEY = "erd_theme"
ERD_THEME_BRIGHT = "Bright"
ERD_THEME_DARK = "Dark"
ERD_THEME_OPTIONS = (ERD_THEME_BRIGHT, ERD_THEME_DARK)

ERD_DIRECTION_KEY = "erd_direction"
ERD_DIRECTION_LR = "Left–Right"
ERD_DIRECTION_TB = "Top–Bottom"
ERD_DIRECTION_OPTIONS = (ERD_DIRECTION_LR, ERD_DIRECTION_TB)
ERD_SHOW_TYPES_KEY = "erd_show_types"
# Mermaid requires a type token; when Show types is off we use this neutral placeholder.
_HIDDEN_TYPE = "col"
_PNG_FILL = {ERD_THEME_BRIGHT: "#ffffff", ERD_THEME_DARK: "#1e1e1e", "default": "#ffffff", "dark": "#1e1e1e"}
_IFRAME_COLORS = {
    ERD_THEME_BRIGHT: ("#ffffff", "#1a1a1a"),
    ERD_THEME_DARK: ("#1e1e1e", "#f0f0f0"),
    "default": ("#ffffff", "#1a1a1a"),
    "dark": ("#1e1e1e", "#f0f0f0"),
}


def mermaid_theme_name(choice: str) -> str:
    """Map UI Bright/Dark (or Mermaid names) to a Mermaid theme id."""
    if choice in (ERD_THEME_DARK, "dark"):
        return "dark"
    return "default"


def mermaid_direction(choice: str) -> str:
    """Map UI layout labels (or TB/LR) to a Mermaid direction id."""
    if choice in (ERD_DIRECTION_TB, "TB", "tb"):
        return "TB"
    return "LR"

_LEFT = {(False, False): "||", (True, False): "|o", (False, True): "}|", (True, True): "}o"}
_RIGHT = {(False, False): "||", (True, False): "o|", (False, True): "|{", (True, True): "o{"}
_INVALID = re.compile(r"[^A-Za-z0-9_]")


@dataclass(frozen=True)
class Cardinality:
    left_zero: bool
    left_many: bool
    right_zero: bool
    right_many: bool
    match_keys: int
    total_keys: int
    fact_match_rows: int = 0
    fact_total_rows: int = 0
    dimension_match_rows: int = 0
    dimension_total_rows: int = 0

    @property
    def pct_match(self) -> str:
        return format_pct(100 * self.match_keys / self.total_keys if self.total_keys else 0.0)

    @property
    def fact_row_match_pct(self) -> str:
        return format_pct(
            100 * self.fact_match_rows / self.fact_total_rows if self.fact_total_rows else 0.0
        )

    @property
    def dimension_row_match_pct(self) -> str:
        return format_pct(
            100 * self.dimension_match_rows / self.dimension_total_rows
            if self.dimension_total_rows
            else 0.0
        )


@dataclass(frozen=True)
class TableProfileMetrics:
    pct_nulls_pk: str | None = None
    is_valid_pk: bool | None = None
    has_duplicates: bool | None = None
    row_count: int | None = None
    duplicate_pct: str | None = None

    @property
    def summary(self) -> str | None:
        parts = []
        if self.row_count is not None:
            parts.append(f"rows {self.row_count}")
        if self.pct_nulls_pk:
            parts.append(f"nulls_pk {self.pct_nulls_pk}")
        if self.is_valid_pk is not None:
            parts.append(f"valid_pk {'yes' if self.is_valid_pk else 'no'}")
        if self.has_duplicates is not None:
            dup = "yes" if self.has_duplicates else "no"
            if self.duplicate_pct:
                dup = f"{dup} {self.duplicate_pct}"
            parts.append(f"duplicates {dup}")
        return " | ".join(parts) if parts else None

    def attribute_lines(self) -> list[str]:
        """Row-count metric only; PK quality is folded into PK attribute comments."""
        if self.row_count is not None:
            return [f'metric rows "{self.row_count}"']
        return []

    def pk_quality_comment(self) -> str | None:
        """Compact nulls / valid / duplicates marks for PK attribute comments."""
        parts: list[str] = []
        if self.pct_nulls_pk:
            parts.append(
                _quality_value(f"{self.pct_nulls_pk} nulls", _pct_positive(self.pct_nulls_pk))
            )
        if self.is_valid_pk is not None:
            parts.append(
                _quality_value("valid" if self.is_valid_pk else "invalid", not self.is_valid_pk)
            )
        if self.has_duplicates is not None:
            if self.has_duplicates:
                text = f"dup {self.duplicate_pct}" if self.duplicate_pct else "dup"
                parts.append(_quality_value(text, True))
            else:
                parts.append(_quality_value("dup 0%", False))
        return "; ".join(parts) if parts else None


WARN_MARK = "!"
OK_MARK = "+"


def _cell_text(value: object) -> str | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    text = str(value).strip()
    return text or None


def _pct_positive(text: str) -> bool:
    cleaned = text.strip().rstrip("%").strip()
    try:
        return float(cleaned) > 0
    except ValueError:
        return False


def _quality_value(text: str, warn: bool) -> str:
    mark = WARN_MARK if warn else OK_MARK
    return _comment(f"{mark} {text}")


def metrics_from_report(frame: pd.DataFrame) -> dict[str, TableProfileMetrics]:
    """Map full table path -> ERD display metrics. Duplicates means total != unique."""
    metrics: dict[str, TableProfileMetrics] = {}
    for _, row in frame.iterrows():
        ref = TableRef(_cell_text(row.get("db")), _cell_text(row.get("schema")), str(row["table"]).strip())
        total = row.get("total_rows")
        unique = row.get("unique_rows")
        total_value = None if total is None or pd.isna(total) else int(total)
        unique_value = None if unique is None or pd.isna(unique) else int(unique)
        has_duplicates = (
            None if total_value is None or unique_value is None else total_value != unique_value
        )
        duplicate_pct = None
        if has_duplicates and total_value:
            duplicate_pct = format_pct(100 * (total_value - unique_value) / total_value)
        valid = row.get("is_valid_pk")
        is_valid = None if valid is None or pd.isna(valid) else bool(valid)
        nulls_text = _cell_text(row.get("pct_nulls_pk"))
        metrics[ref.full_path] = TableProfileMetrics(
            pct_nulls_pk=nulls_text,
            is_valid_pk=is_valid,
            has_duplicates=has_duplicates,
            row_count=unique_value if unique_value is not None else total_value,
            duplicate_pct=duplicate_pct,
        )
    return metrics


def cardinality(raw: pd.DataFrame) -> Cardinality:
    """`raw` holds `result`, `t1_rows`, and `t2_rows` per key, as `read_raw` returns."""
    match = raw[raw["result"] == "match"]
    fact_total = int(raw["t1_rows"].sum())
    dimension_total = int(raw["t2_rows"].sum())
    fact_match = int(match["t1_rows"].sum()) if len(match) else 0
    dimension_match = int(match["t2_rows"].sum()) if len(match) else 0
    return Cardinality(
        left_zero=bool((raw["result"] == "unused dimension").any()),
        left_many=bool((match["t1_rows"] > 1).any()),
        right_zero=bool((raw["result"] == "missing dimension").any()),
        right_many=bool((match["t2_rows"] > 1).any()),
        match_keys=len(match),
        total_keys=len(raw),
        fact_match_rows=fact_match,
        fact_total_rows=fact_total,
        dimension_match_rows=dimension_match,
        dimension_total_rows=dimension_total,
    )


@dataclass(frozen=True)
class Edge:
    relationship: Relationship
    cardinality: Cardinality | None

    @property
    def status(self) -> str:
        if self.cardinality is None:
            return NOT_PROFILED
        return PROFILED if self.cardinality.match_keys else NO_MATCH


def _side(ref: TableRef, columns: Sequence[str]) -> tuple[str, tuple[str, ...]]:
    return ref.full_path.lower(), tuple(column.lower() for column in columns)


def merge_edges(
    relationships: Sequence[Relationship], cardinalities: Mapping[str, Cardinality]
) -> list[Edge]:
    """One edge per pair of sides. The first orientation with a result wins."""
    groups: dict[frozenset, list[Relationship]] = {}
    for relationship in relationships:
        key = frozenset(
            [
                _side(relationship.fact, relationship.fact_columns),
                _side(relationship.dimension, relationship.dimension_columns),
            ]
        )
        groups.setdefault(key, []).append(relationship)
    edges = []
    for members in groups.values():
        chosen = next((item for item in members if item.relationship_id in cardinalities), members[0])
        edges.append(Edge(chosen, cardinalities.get(chosen.relationship_id)))
    return edges


def fk_columns(edge: Edge) -> list[tuple[TableRef, tuple[str, ...]]]:
    """Every join column on a drawn relationship is marked FK (both ends)."""
    relationship = edge.relationship
    return [
        (relationship.fact, relationship.fact_columns),
        (relationship.dimension, relationship.dimension_columns),
    ]


def _token(text: str | None, fallback: str) -> str:
    cleaned = _INVALID.sub("_", (text or "").strip())
    if not cleaned:
        return fallback
    return f"_{cleaned}" if cleaned[0].isdigit() else cleaned


def _type(column_type: str | None) -> str:
    return _token((column_type or "").split("(")[0], "unknown")


def _comment(*parts: str | None) -> str:
    text = " ".join(" ".join((part or "").split()) for part in parts if part and part.strip())
    return text.replace('"', "'")


def entity_ids(refs: Sequence[TableRef]) -> dict[TableRef, str]:
    """Table name ids; clashes get the schema, then the database, then a counter."""
    ids: dict[TableRef, str] = {}
    taken: set[str] = set()
    names = [_token(ref.table, "table") for ref in refs]
    for ref, name in zip(refs, names):
        candidates = [name]
        if names.count(name) > 1:
            candidates = [
                _token(f"{ref.schema}_{ref.table}", name) if ref.schema else name,
                _token("_".join(ref.parts), name),
            ]
        chosen = next((item for item in candidates if item not in taken), None)
        counter = 2
        while chosen is None:
            if f"{candidates[-1]}_{counter}" not in taken:
                chosen = f"{candidates[-1]}_{counter}"
            counter += 1
        taken.add(chosen)
        ids[ref] = chosen
    return ids


def _attribute(
    row: DetailRow,
    flags: list[str],
    *,
    show_types: bool = False,
    quality: str | None = None,
) -> str:
    name = _token(row.column_name, "column")
    renamed = row.column_name if name != row.column_name else None
    type_token = _type(row.column_type) if show_types else _HIDDEN_TYPE
    line = f"{type_token} {name}"
    if flags:
        line += " " + ", ".join(flags)
    comment = _comment(renamed, row.column_description, quality)
    if comment:
        line += f' "{comment}"'
    return line


def _label(edge: Edge) -> str:
    relationship = edge.relationship
    columns = f"{', '.join(relationship.fact_columns)} = {', '.join(relationship.dimension_columns)}"
    dim = relationship.dimension.table
    fact = relationship.fact.table
    if edge.status == PROFILED and edge.cardinality is not None:
        note = (
            f"{dim} joins {fact} through {columns} "
            f"(fact match {edge.cardinality.fact_row_match_pct}; "
            f"dim match {edge.cardinality.dimension_row_match_pct})"
        )
    else:
        note = f"{columns} ({edge.status})"
    return _comment(note)


def _markers(edge: Edge) -> str:
    if edge.status != PROFILED:
        return "}o..o{"
    found = edge.cardinality
    return f"{_LEFT[(found.left_zero, found.left_many)]}--{_RIGHT[(found.right_zero, found.right_many)]}"


def render_erd(
    details: Sequence[DetailRow],
    edges: Sequence[Edge],
    tables: Collection[str] | None = None,
    keys_only: bool = False,
    profiles: Mapping[str, TableProfileMetrics] | None = None,
    *,
    direction: str = "LR",
    show_types: bool = False,
) -> str:
    """`tables` holds the full paths to show; None shows every table.

    `direction` is Mermaid TB/LR (default LR). Column types are omitted unless
    `show_types` is true (a neutral `col` token keeps Mermaid's attribute grammar valid).
    """
    profiles = profiles or {}
    layout = mermaid_direction(direction)
    columns: dict[TableRef, list[DetailRow]] = {}
    for row in sorted(details, key=lambda item: item.column_order or 0):
        columns.setdefault(row.ref, []).append(row)
    refs = sorted(columns, key=lambda ref: ref.full_path.lower())
    ids = entity_ids(refs)
    shown = {ref for ref in refs if tables is None or ref.full_path in tables}
    by_path = {ref.full_path.lower(): ref for ref in refs}

    drawn = []
    for edge in edges:
        fact = by_path.get(edge.relationship.fact.full_path.lower())
        dimension = by_path.get(edge.relationship.dimension.full_path.lower())
        if fact in shown and dimension in shown:
            drawn.append((edge, fact, dimension))

    foreign: set[tuple[str, str]] = set()
    for edge, _, _ in drawn:
        for ref, cols in fk_columns(edge):
            foreign.update((ref.full_path.lower(), column.lower()) for column in cols)

    lines = ["erDiagram", f"    direction {layout}"]
    for ref in refs:
        if ref not in shown:
            continue
        metrics = profiles.get(ref.full_path) or profiles.get(ref.full_path.lower())
        quality = metrics.pk_quality_comment() if metrics else None
        lines.append(f'    {ids[ref]}["{ref.full_path}"] {{')
        pk_seen = False
        for row in columns[ref]:
            flags = (["PK"] if row.is_pk else []) + (
                ["FK"] if (ref.full_path.lower(), row.column_name.lower()) in foreign else []
            )
            if keys_only and not flags:
                continue
            mark = quality if row.is_pk else None
            if row.is_pk:
                pk_seen = True
            lines.append(f"        {_attribute(row, flags, show_types=show_types, quality=mark)}")
        if metrics and quality and not pk_seen:
            lines.append(f'        metric quality "{quality}"')
        if metrics:
            for line in metrics.attribute_lines():
                lines.append(f"        {line}")
        lines.append("    }")
    for edge, fact, dimension in drawn:
        lines.append(f'    {ids[fact]} {_markers(edge)} {ids[dimension]} : "{_label(edge)}"')
    return "\n".join(lines) + "\n"


def erd_path(model_name: str, root: Path | None = None) -> Path:
    folder = model_folder(model_name, root)
    return folder / ERD_DIR / f"{folder.name}_erd.mmd"


def save_erd(text: str, model_name: str, root: Path | None = None) -> Path:
    """Writes only when the content changed."""
    path = erd_path(model_name, root)
    if not path.exists() or path.read_text(encoding="utf-8") != text:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return path


def mermaid_html(
    text: str,
    theme: str = "default",
    *,
    downloads: bool = False,
    file_stem: str = "erd",
) -> str:
    """Catalog text is escaped into the <pre>; Mermaid reads it back as plain text.

    When `downloads` is true, the iframe offers SVG and PNG buttons for the rendered diagram.
    Bright (`default`) and Dark (`dark`) also set iframe chrome and PNG canvas fill.
    """
    mermaid_theme = mermaid_theme_name(theme)
    background, foreground = _IFRAME_COLORS.get(theme) or _IFRAME_COLORS[mermaid_theme]
    png_fill = _PNG_FILL.get(theme) or _PNG_FILL[mermaid_theme]
    stem = html.escape(file_stem or "erd")
    toolbar = ""
    download_script = ""
    if downloads:
        toolbar = f"""
<div id="downloads" style="display:flex;gap:8px;padding:8px;flex-wrap:wrap;background:{background};color:{foreground};">
  <button type="button" id="download-svg" disabled>Download SVG</button>
  <button type="button" id="download-png" disabled>Download PNG</button>
</div>
"""
        download_script = f"""
  const svgNode = document.querySelector("#erd svg");
  const svgButton = document.getElementById("download-svg");
  const pngButton = document.getElementById("download-png");
  function downloadBlob(filename, blob) {{
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  }}
  function svgPixelSize(node) {{
    const box = node.viewBox && node.viewBox.baseVal;
    const rect = node.getBoundingClientRect();
    const width = Math.max(
      1,
      Math.ceil((box && box.width) || node.clientWidth || rect.width || 800)
    );
    const height = Math.max(
      1,
      Math.ceil((box && box.height) || node.clientHeight || rect.height || 600)
    );
    return {{ width, height }};
  }}
  function cloneSvgForExport(node) {{
    const clone = node.cloneNode(true);
    if (!clone.getAttribute("xmlns")) {{
      clone.setAttribute("xmlns", "http://www.w3.org/2000/svg");
    }}
    const {{ width, height }} = svgPixelSize(node);
    clone.setAttribute("width", String(width));
    clone.setAttribute("height", String(height));
    return {{ clone, width, height }};
  }}
  if (svgNode && svgButton && pngButton) {{
    svgButton.disabled = false;
    pngButton.disabled = false;
    svgButton.onclick = () => {{
      const {{ clone }} = cloneSvgForExport(svgNode);
      const payload = new XMLSerializer().serializeToString(clone);
      downloadBlob("{stem}.svg", new Blob([payload], {{ type: "image/svg+xml;charset=utf-8" }}));
    }};
    pngButton.onclick = async () => {{
      try {{
        const {{ clone, width, height }} = cloneSvgForExport(svgNode);
        const payload = new XMLSerializer().serializeToString(clone);
        // data: URL with explicit width/height is more reliable than blob for Image→canvas
        const url = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(payload);
        const image = new Image();
        await new Promise((resolve, reject) => {{
          image.onload = () => resolve();
          image.onerror = () => reject(new Error("Could not rasterize SVG for PNG"));
          image.src = url;
        }});
        const canvas = document.createElement("canvas");
        canvas.width = width;
        canvas.height = height;
        const context = canvas.getContext("2d");
        context.fillStyle = "{png_fill}";
        context.fillRect(0, 0, width, height);
        context.drawImage(image, 0, 0, width, height);
        const png = await new Promise((resolve, reject) => {{
          canvas.toBlob((blob) => {{
            if (blob) resolve(blob);
            else reject(new Error("PNG encoding failed"));
          }}, "image/png");
        }});
        downloadBlob("{stem}.png", png);
      }} catch (error) {{
        const message = error && error.message ? error.message : String(error);
        window.alert("PNG download failed: " + message);
      }}
    }};
  }}
"""
    return f"""<!doctype html>
<html><head><meta charset="utf-8">
<style>
body {{ margin: 0; font-family: sans-serif; background: {background}; color: {foreground}; }}
#erd {{ overflow: auto; }}
#fallback {{ color: {foreground}; padding: 8px; }}
</style>
</head><body>
{toolbar}
<div id="erd"><pre class="mermaid">{html.escape(text)}</pre></div>
<p id="fallback" hidden>Mermaid could not load. Use the code below, for example in mermaid.live.</p>
<script type="module">
try {{
  const {{ default: mermaid }} = await import("{MERMAID_URL}");
  mermaid.initialize({{
    startOnLoad: false,
    securityLevel: "strict",
    theme: "{mermaid_theme}",
    layout: "elk",
    er: {{ nodeSpacing: 80, rankSpacing: 60 }},
  }});
  await mermaid.run({{ querySelector: ".mermaid" }});
  for (const node of document.querySelectorAll("#erd text")) {{
    const value = (node.textContent || "").trim();
    if (value.startsWith("{WARN_MARK} ")) {{
      node.style.fill = "#c0392b";
      node.style.fontWeight = "700";
    }} else if (value.startsWith("{OK_MARK} ")) {{
      node.style.fill = "#1e8449";
    }}
  }}
  {download_script}
}} catch (error) {{
  document.getElementById("erd").hidden = true;
  const fallback = document.getElementById("fallback");
  fallback.hidden = false;
  fallback.title = String(error);
}}
</script>
</body></html>
"""
