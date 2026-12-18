"""Case 5: one report row per table from the saved data-profile results.

The rules come from pains/5-data-profile-analysis.md:
- `duplicates` is true when `total_rows` equals `unique_rows`.
- `is_valid_pk` is true when `unique_rows` equals `pk_uniqueness`.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from pathlib import Path
from typing import Sequence

import pandas as pd

from data_profiler.dialects import Mode
from data_profiler.execution import result_folder
from data_profiler.profiling import model_folder
from data_profiler.tables import TableRef, TableSpec

REPORT_COLUMNS = (
    "db",
    "schema",
    "table",
    "total_rows",
    "unique_rows",
    "duplicates",
    "pk_tested",
    "pk_uniqueness",
    "pct_nulls_pk",
    "is_valid_pk",
    "nulls_pk_con",
)
ANALYSIS_DIR = "data_profile_analysis"


class AnalysisError(RuntimeError):
    pass


@dataclass
class TableResult:
    ref: TableRef
    metrics: dict[str, int] = field(default_factory=dict)
    nulls: dict[str, int] = field(default_factory=dict)


@dataclass
class Report:
    frame: pd.DataFrame
    missing: list[str]
    sources: list[Path]


def _text(value: object) -> str | None:
    text = "" if value is None else str(value).strip()
    return text or None


def format_pct(value: float) -> str:
    text = f"{round(value, 2):.2f}".rstrip("0").rstrip(".")
    return f"{text}%"


def read_results(folder: Path) -> tuple[dict[str, TableResult], list[Path]]:
    """Newest CSV wins when two files hold the same table."""
    files = sorted(folder.glob("*.csv"), key=lambda path: (path.stat().st_mtime, path.name))
    tables: dict[str, TableResult] = {}
    for path in files:
        per_file: dict[str, TableResult] = {}
        with path.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames is None:
                continue
            reader.fieldnames = [name.strip().lower() for name in reader.fieldnames]
            for row in reader:
                ref = TableRef(_text(row.get("db")), _text(row.get("schema")), row["table"].strip())
                result = per_file.setdefault(ref.full_path, TableResult(ref))
                metric = row["metric_name"].strip()
                value = int(float(row["metric_value"]))
                if metric == "nulls_pk":
                    result.nulls[row["column_name"].strip()] = value
                else:
                    result.metrics[metric] = value
        tables.update(per_file)
    return tables, files


def _report_row(result: TableResult, spec: TableSpec | None) -> dict[str, object]:
    total = result.metrics.get("total_rows")
    unique = result.metrics.get("unique_rows")
    row: dict[str, object] = {
        "db": result.ref.database or "",
        "schema": result.ref.schema or "",
        "table": result.ref.table,
        "total_rows": total,
        "unique_rows": unique,
        "duplicates": None if total is None or unique is None else total == unique,
        "pk_tested": None,
        "pk_uniqueness": None,
        "pct_nulls_pk": None,
        "is_valid_pk": None,
        "nulls_pk_con": None,
    }
    keys = list(result.nulls)
    if not keys or "pk_uniqueness" not in result.metrics:
        return row
    if spec is not None:
        position = {key: index for index, key in enumerate(spec.keys)}
        keys.sort(key=lambda key: position.get(key, len(position)))

    uniqueness = result.metrics["pk_uniqueness"]
    base = unique or 0
    shares = {key: (100 * result.nulls[key] / base if base else 0.0) for key in keys}
    total_share = 100 * sum(result.nulls.values()) / (base * len(keys)) if base else 0.0
    ordered = sorted(keys, key=lambda key: (-round(shares[key], 2), key))
    row.update(
        pk_tested=", ".join(keys),
        pk_uniqueness=uniqueness,
        pct_nulls_pk=format_pct(total_share),
        is_valid_pk=unique == uniqueness,
        nulls_pk_con=" | ".join(f"{key}: {format_pct(shares[key])}" for key in ordered),
    )
    return row


def build_report(results: dict[str, TableResult], tables: Sequence[TableSpec]) -> tuple[pd.DataFrame, list[str]]:
    specs = {spec.ref.full_path: spec for spec in tables}
    rows = [
        _report_row(result, specs.get(path))
        for path, result in sorted(results.items(), key=lambda item: item[0].lower())
    ]
    frame = pd.DataFrame(rows, columns=list(REPORT_COLUMNS))
    for column in ("total_rows", "unique_rows", "pk_uniqueness"):
        frame[column] = frame[column].astype("Int64")
    for column in ("duplicates", "is_valid_pk"):
        frame[column] = frame[column].astype("boolean")
    missing = sorted(path for path in specs if path not in results)
    return frame, missing


def report_path(
    model_name: str,
    mode: Mode,
    root: Path | None = None,
    *,
    connection_id: str | None = None,
) -> Path:
    from data_profiler.execution import connection_dir_name

    base = model_folder(model_name, root)
    scoped = base / connection_dir_name(connection_id) / ANALYSIS_DIR / f"data_profile_report_{mode}.csv"
    if connection_id is None:
        legacy = base / ANALYSIS_DIR / f"data_profile_report_{mode}.csv"
        if legacy.exists() and not scoped.exists():
            return legacy
    return scoped


def create_report(
    model_name: str,
    mode: Mode,
    tables: Sequence[TableSpec],
    root: Path | None = None,
    *,
    connection_id: str | None = None,
) -> Report:
    folder = result_folder(model_name, mode, root, connection_id=connection_id)
    results, sources = read_results(folder) if folder.exists() else ({}, [])
    if not sources:
        raise AnalysisError(f"No results in {folder}. Run the generated SQL first.")
    frame, missing = build_report(results, tables)
    path = report_path(model_name, mode, root, connection_id=connection_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False)
    return Report(frame, missing, sources)


def load_report(
    model_name: str,
    mode: Mode,
    root: Path | None = None,
    *,
    connection_id: str | None = None,
) -> pd.DataFrame | None:
    path = report_path(model_name, mode, root, connection_id=connection_id)
    if not path.exists():
        return None
    frame = pd.read_csv(path, dtype=str, keep_default_na=False)
    for column in ("total_rows", "unique_rows", "pk_uniqueness"):
        frame[column] = pd.to_numeric(frame[column].replace("", None)).astype("Int64")
    for column in ("duplicates", "is_valid_pk"):
        frame[column] = frame[column].map({"True": True, "False": False}).astype("boolean")
    return frame


def preferred_profile_report(
    model_name: str,
    root: Path | None = None,
    *,
    connection_id: str | None = None,
) -> pd.DataFrame | None:
    """Prefer not_safe analysis, else safe, for the chosen ODBC connection."""
    for mode in ("not_safe", "safe"):
        frame = load_report(model_name, mode, root, connection_id=connection_id)
        if frame is not None and not frame.empty:
            return frame
    return None


def _is_false(value: object) -> bool:
    return str(value).strip().lower() == "false"


def invalid_key_tables(report: pd.DataFrame, tables: Sequence[TableSpec]) -> list[TableSpec]:
    """Model tables whose report row has is_valid_pk false."""
    invalid = {
        TableRef(_text(row["db"]), _text(row["schema"]), str(row["table"])).full_path
        for _, row in report.iterrows()
        if _is_false(row["is_valid_pk"])
    }
    return [spec for spec in tables if spec.ref.full_path in invalid]
