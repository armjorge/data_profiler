"""Case 3: batches of generated SQL written under ./output/<model_name>/."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Sequence

from data_profiler.dialects import Mode, get_dialect
from data_profiler.tables import TableSpec

DEFAULT_BATCH_SIZE = 10
PROFILE_SQL_DIR = "data_profile_sql"
VARIATIONS_SQL_DIR = "variations_sql"


def output_root() -> Path:
    return Path.cwd() / "output"


def model_folder(model_name: str, root: Path | None = None) -> Path:
    safe = re.sub(r"[^0-9A-Za-z_.-]+", "_", model_name.strip()).strip("._") or "model"
    return (root or output_root()) / safe


def batches(tables: Sequence[TableSpec], size: int) -> list[list[TableSpec]]:
    if size < 1:
        raise ValueError("batch size must be at least 1")
    ordered = sorted(tables, key=lambda spec: spec.ref.full_path.lower())
    return [ordered[start : start + size] for start in range(0, len(ordered), size)]


def batch_hash(
    provider: str, mode: Mode, batch: Sequence[TableSpec], include_columns: bool = False
) -> str:
    entries = []
    for spec in sorted(batch, key=lambda item: item.ref.full_path.lower()):
        entry = f"{spec.ref.full_path}|{','.join(sorted(spec.keys))}"
        if include_columns:
            entry += f"|{','.join(sorted(spec.non_key_columns))}"
        entries.append(entry)
    payload = "\n".join([provider, mode, *entries])
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:12]


def file_name(provider: str, mode: Mode, digest: str) -> str:
    return f"{provider}_{mode}_{digest}.sql"


@dataclass
class WriteResult:
    folder: Path
    files: list[Path] = field(default_factory=list)
    removed: list[Path] = field(default_factory=list)
    tables_without_keys: list[str] = field(default_factory=list)


def _write_batches(
    folder: Path,
    provider: str,
    mode: Mode,
    groups: list[list[TableSpec]],
    render,
    include_columns: bool,
) -> WriteResult:
    folder.mkdir(parents=True, exist_ok=True)
    result = WriteResult(folder)
    for group in groups:
        path = folder / file_name(provider, mode, batch_hash(provider, mode, group, include_columns))
        path.write_text(render(group), encoding="utf-8")
        result.files.append(path)
    written = set(result.files)
    for stale in folder.glob(f"{provider}_{mode}_*.sql"):
        if stale not in written:
            stale.unlink()
            result.removed.append(stale)
    return result


def write_profile_sql(
    model_name: str,
    provider: str,
    mode: Mode,
    tables: Sequence[TableSpec],
    batch_size: int = DEFAULT_BATCH_SIZE,
    root: Path | None = None,
) -> WriteResult:
    """Raises UnsupportedProviderError before writing anything."""
    dialect = get_dialect(provider)
    folder = model_folder(model_name, root) / PROFILE_SQL_DIR
    result = _write_batches(
        folder,
        dialect.name,
        mode,
        batches(tables, batch_size),
        lambda group: dialect.data_profile(group, mode),
        include_columns=False,
    )
    result.tables_without_keys = sorted(spec.ref.full_path for spec in tables if not spec.keys)
    return result


def write_variation_sql(
    model_name: str,
    provider: str,
    mode: Mode,
    tables: Sequence[TableSpec],
    batch_size: int = DEFAULT_BATCH_SIZE,
    root: Path | None = None,
) -> WriteResult:
    """Only tables with keys and at least one non-key column are written."""
    dialect = get_dialect(provider)
    usable = [spec for spec in tables if spec.keys and spec.non_key_columns]
    folder = model_folder(model_name, root) / VARIATIONS_SQL_DIR
    return _write_batches(
        folder,
        dialect.name,
        mode,
        batches(usable, batch_size),
        dialect.variations,
        include_columns=True,
    )
