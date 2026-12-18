"""Relationships case 5: collapse each relationship's per-key rows.

The summary is the pains query
`SELECT result, kind_of_join, COUNT(*), SUM(t1_rows), SUM(t2_rows) ... GROUP BY result, kind_of_join`
plus each group's share of the keys and of the fact rows. The kind of join reads
from the left table to the right one: one t1 row meeting many t2 rows is one to many.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

import pandas as pd

from data_profiler.analysis import format_pct
from data_profiler.profiling import model_folder
from data_profiler.relationships import Relationship, relationship_result_path

RAW_COLUMNS = ("joined_keys", "result", "t1_rows", "t2_rows", "kind_of_join")
SUMMARY_COLUMNS = ("result", "kind_of_join", "keys", "t1_rows", "t2_rows", "pct_keys", "pct_t1_rows")
REPORT_COLUMNS = ("relationship", *SUMMARY_COLUMNS)
RELATIONSHIPS_ANALYSIS_DIR = "relationships_analysis"
REPORT_FILE = "relationships_report.csv"

# The SQL names the kind from the dimension's side; the analysis reads t1 to t2.
LEFT_TO_RIGHT = {"one to many": "many to one", "many to one": "one to many"}

ORDER = (
    ("match", "one to one"),
    ("match", "one to many"),
    ("match", "many to one"),
    ("match", "many to many"),
    ("missing dimension", ""),
    ("unused dimension", ""),
)


class RelationshipAnalysisError(RuntimeError):
    pass


@dataclass
class RelationshipReport:
    frame: pd.DataFrame
    missing: list[str]
    sources: list[Path]


def read_raw(path: Path) -> pd.DataFrame:
    frame = pd.read_csv(path, dtype=str, keep_default_na=False)
    frame.columns = [str(column).strip().lower() for column in frame.columns]
    absent = [column for column in RAW_COLUMNS if column not in frame.columns]
    if absent:
        raise RelationshipAnalysisError(f"{path.name} lacks the column(s): {', '.join(absent)}")
    frame = frame[list(RAW_COLUMNS)].copy()
    for column in ("t1_rows", "t2_rows"):
        frame[column] = pd.to_numeric(frame[column].replace("", "0")).astype("int64")
    frame["kind_of_join"] = frame["kind_of_join"].replace(LEFT_TO_RIGHT)
    return frame


def _share(value: int, total: int) -> str:
    return format_pct(100 * value / total if total else 0.0)


def summarize(raw: pd.DataFrame) -> pd.DataFrame:
    if raw.empty:
        return pd.DataFrame(columns=list(SUMMARY_COLUMNS))
    grouped = (
        raw.groupby(["result", "kind_of_join"], sort=False)
        .agg(keys=("result", "size"), t1_rows=("t1_rows", "sum"), t2_rows=("t2_rows", "sum"))
        .reset_index()
    )
    position = {group: index for index, group in enumerate(ORDER)}
    grouped["_order"] = [
        position.get((result, kind), len(ORDER))
        for result, kind in zip(grouped["result"], grouped["kind_of_join"])
    ]
    grouped = grouped.sort_values(["_order", "result", "kind_of_join"]).drop(columns="_order")
    total_keys = int(grouped["keys"].sum())
    total_fact = int(grouped["t1_rows"].sum())
    grouped["pct_keys"] = [_share(int(value), total_keys) for value in grouped["keys"]]
    grouped["pct_t1_rows"] = [_share(int(value), total_fact) for value in grouped["t1_rows"]]
    return grouped[list(SUMMARY_COLUMNS)].reset_index(drop=True)


def report_path(
    model_name: str,
    root: Path | None = None,
    *,
    connection_id: str | None = None,
) -> Path:
    from data_profiler.execution import connection_dir_name

    base = model_folder(model_name, root)
    scoped = base / connection_dir_name(connection_id) / RELATIONSHIPS_ANALYSIS_DIR / REPORT_FILE
    if connection_id is None:
        legacy = base / RELATIONSHIPS_ANALYSIS_DIR / REPORT_FILE
        if legacy.exists() and not scoped.exists():
            return legacy
    return scoped


def build_report(
    model_name: str,
    provider: str,
    relationships: Sequence[Relationship],
    root: Path | None = None,
    *,
    connection_id: str | None = None,
) -> RelationshipReport:
    parts, missing, sources = [], [], []
    for relationship in relationships:
        path = relationship_result_path(
            model_name, provider, relationship, root, connection_id=connection_id
        )
        if not path.exists():
            missing.append(relationship.label)
            continue
        summary = summarize(read_raw(path))
        summary.insert(0, "relationship", relationship.label)
        parts.append(summary)
        sources.append(path)
    frame = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=list(REPORT_COLUMNS))
    return RelationshipReport(frame[list(REPORT_COLUMNS)], missing, sources)


def create_report(
    model_name: str,
    provider: str,
    relationships: Sequence[Relationship],
    root: Path | None = None,
    *,
    connection_id: str | None = None,
) -> RelationshipReport:
    report = build_report(
        model_name, provider, relationships, root, connection_id=connection_id
    )
    if not report.sources:
        raise RelationshipAnalysisError(
            "No relationship has a result yet. Run its SQL in 4. Query generated SQL first."
        )
    path = report_path(model_name, root, connection_id=connection_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    report.frame.to_csv(path, index=False)
    return report


def load_report(
    model_name: str,
    root: Path | None = None,
    *,
    connection_id: str | None = None,
) -> pd.DataFrame | None:
    path = report_path(model_name, root, connection_id=connection_id)
    if not path.exists():
        return None
    frame = pd.read_csv(path, dtype=str, keep_default_na=False)
    for column in ("keys", "t1_rows", "t2_rows"):
        frame[column] = pd.to_numeric(frame[column]).astype("int64")
    return frame
