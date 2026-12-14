"""Model ERD: a Mermaid erDiagram from the catalog and the relationship results.

Cardinality is strict and comes from the raw per-key counts of each relationship:
the left (t1) end allows zero when a key is only in t2 and is many when a matching
key repeats in t1; the right (t2) end mirrors that. The FK goes on the side that
holds many rows per key, whatever direction the relationship was declared in.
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
MERMAID_URL = "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs"

PROFILED = "profiled"
NOT_PROFILED = "not profiled"
NO_MATCH = "0% match"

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

    @property
    def pct_match(self) -> str:
        return format_pct(100 * self.match_keys / self.total_keys if self.total_keys else 0.0)


def cardinality(raw: pd.DataFrame) -> Cardinality:
    """`raw` holds `result`, `t1_rows`, and `t2_rows` per key, as `read_raw` returns."""
    match = raw[raw["result"] == "match"]
    return Cardinality(
        left_zero=bool((raw["result"] == "unused dimension").any()),
        left_many=bool((match["t1_rows"] > 1).any()),
        right_zero=bool((raw["result"] == "missing dimension").any()),
        right_many=bool((match["t2_rows"] > 1).any()),
        match_keys=len(match),
        total_keys=len(raw),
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


def fk_columns(edge: Edge) -> tuple[TableRef, tuple[str, ...]]:
    relationship = edge.relationship
    found = edge.cardinality
    if edge.status == PROFILED and found and not found.left_many and found.right_many:
        return relationship.dimension, relationship.dimension_columns
    return relationship.fact, relationship.fact_columns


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


def _attribute(row: DetailRow, flags: list[str]) -> str:
    name = _token(row.column_name, "column")
    renamed = row.column_name if name != row.column_name else None
    line = f"{_type(row.column_type)} {name}"
    if flags:
        line += " " + ", ".join(flags)
    comment = _comment(renamed, row.column_description)
    if comment:
        line += f' "{comment}"'
    return line


def _label(edge: Edge) -> str:
    relationship = edge.relationship
    columns = f"{', '.join(relationship.fact_columns)} = {', '.join(relationship.dimension_columns)}"
    if edge.status == PROFILED:
        note = f"{edge.cardinality.pct_match} of keys match"
    else:
        note = edge.status
    return _comment(f"{columns} ({note})")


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
) -> str:
    """`tables` holds the full paths to show; None shows every table."""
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
        ref, fk = fk_columns(edge)
        foreign.update((ref.full_path.lower(), column.lower()) for column in fk)

    lines = ["erDiagram"]
    for ref in refs:
        if ref not in shown:
            continue
        lines.append(f'    {ids[ref]}["{ref.full_path}"] {{')
        for row in columns[ref]:
            flags = (["PK"] if row.is_pk else []) + (
                ["FK"] if (ref.full_path.lower(), row.column_name.lower()) in foreign else []
            )
            if keys_only and not flags:
                continue
            lines.append(f"        {_attribute(row, flags)}")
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


def mermaid_html(text: str, theme: str = "default") -> str:
    """Catalog text is escaped into the <pre>; Mermaid reads it back as plain text."""
    return f"""<!doctype html>
<html><head><meta charset="utf-8">
<style>body {{ margin: 0; font-family: sans-serif; }} #erd {{ overflow: auto; }}</style>
</head><body>
<div id="erd"><pre class="mermaid">{html.escape(text)}</pre></div>
<p id="fallback" hidden>Mermaid could not load. Use the code below, for example in mermaid.live.</p>
<script type="module">
try {{
  const {{ default: mermaid }} = await import("{MERMAID_URL}");
  mermaid.initialize({{ startOnLoad: false, securityLevel: "strict", theme: "{theme}" }});
  await mermaid.run({{ querySelector: ".mermaid" }});
}} catch (error) {{
  document.getElementById("erd").hidden = true;
  const fallback = document.getElementById("fallback");
  fallback.hidden = false;
  fallback.title = String(error);
}}
</script>
</body></html>
"""
