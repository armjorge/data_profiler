"""Relationships case 3: one SQL file per active relationship of a model.

The fact table is the relationship's source and the dimension is its reference.
Files are named from the provider and the relationship's tables and columns, so
the analysis finds each result again from the model's current relationships.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Sequence

from data_profiler.catalog.relations import Link
from data_profiler.dialects import get_dialect
from data_profiler.dialects.duckdb.relationships import relationship_sql as duckdb_sql
from data_profiler.dialects.redshift.relationships import relationship_sql as redshift_sql
from data_profiler.dialects.snowflake.relationships import relationship_sql as snowflake_sql
from data_profiler.profiling import WriteResult, model_folder
from data_profiler.tables import TableRef

RELATIONSHIPS_SQL_DIR = "relationships_sql"
RELATIONSHIPS_ODBC_DIR = "relationships_odbc"
FILE_KIND = "relationship"

_RENDERERS: dict[str, Callable[..., str]] = {
    "snowflake": snowflake_sql,
    "duckdb": duckdb_sql,
    "redshift": redshift_sql,
}


@dataclass(frozen=True)
class Relationship:
    relationship_id: str
    fact: TableRef
    fact_columns: tuple[str, ...]
    dimension: TableRef
    dimension_columns: tuple[str, ...]

    @property
    def label(self) -> str:
        return (
            f"{self.fact.full_path}({', '.join(self.fact_columns)}) -> "
            f"{self.dimension.full_path}({', '.join(self.dimension_columns)})"
        )


def model_relationships(links: Sequence[Link]) -> list[Relationship]:
    grouped: dict[str, list[Link]] = {}
    for link in links:
        grouped.setdefault(link.relationship_id, []).append(link)
    relationships = []
    for relationship_id, pairs in grouped.items():
        pairs.sort(key=lambda link: link.pair_order)
        relationships.append(
            Relationship(
                relationship_id,
                pairs[0].source.ref,
                tuple(link.source.column_name for link in pairs),
                pairs[0].target.ref,
                tuple(link.target.column_name for link in pairs),
            )
        )
    return sorted(relationships, key=lambda item: (item.label.lower(), item.relationship_id))


def relationship_hash(provider: str, relationship: Relationship) -> str:
    payload = "\n".join(
        [
            provider,
            relationship.fact.full_path.lower(),
            ",".join(column.lower() for column in relationship.fact_columns),
            relationship.dimension.full_path.lower(),
            ",".join(column.lower() for column in relationship.dimension_columns),
        ]
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:12]


def relationship_file_name(provider: str, relationship: Relationship) -> str:
    return f"{provider}_{FILE_KIND}_{relationship_hash(provider, relationship)}.sql"


def _file_pattern(provider: str = "[a-z0-9]+") -> re.Pattern[str]:
    return re.compile(rf"^{provider}_{FILE_KIND}_[0-9a-f]+\.sql$")


def write_relationship_sql(
    model_name: str,
    provider: str,
    relationships: Sequence[Relationship],
    root: Path | None = None,
) -> WriteResult:
    """Raises UnsupportedProviderError before writing anything."""
    name = get_dialect(provider).name
    render = _RENDERERS[name]
    folder = model_folder(model_name, root) / RELATIONSHIPS_SQL_DIR
    result = WriteResult(folder)
    if not relationships and not folder.exists():
        return result
    folder.mkdir(parents=True, exist_ok=True)
    for relationship in relationships:
        path = folder / relationship_file_name(name, relationship)
        path.write_text(
            render(
                relationship.fact,
                relationship.fact_columns,
                relationship.dimension,
                relationship.dimension_columns,
                relationship.label,
            ),
            encoding="utf-8",
        )
        if path not in result.files:
            result.files.append(path)
    written = set(result.files)
    pattern = _file_pattern(re.escape(name))
    for stale in sorted(folder.glob("*.sql")):
        if pattern.match(stale.name) and stale not in written:
            stale.unlink()
            result.removed.append(stale)
    return result


def relationship_sql_files(model_name: str, root: Path | None = None) -> list[Path]:
    folder = model_folder(model_name, root) / RELATIONSHIPS_SQL_DIR
    pattern = _file_pattern()
    return sorted(path for path in folder.glob("*.sql") if pattern.match(path.name))


def relationship_result_folder(
    model_name: str,
    root: Path | None = None,
    *,
    connection_id: str | None = None,
) -> Path:
    from data_profiler.execution import connection_dir_name

    base = model_folder(model_name, root)
    scoped = base / connection_dir_name(connection_id) / RELATIONSHIPS_ODBC_DIR
    if connection_id is None:
        legacy = base / RELATIONSHIPS_ODBC_DIR
        if legacy.exists() and not scoped.exists():
            return legacy
    return scoped


def relationship_result_path(
    model_name: str,
    provider: str,
    relationship: Relationship,
    root: Path | None = None,
    *,
    connection_id: str | None = None,
) -> Path:
    stem = Path(relationship_file_name(get_dialect(provider).name, relationship)).stem
    return relationship_result_folder(model_name, root, connection_id=connection_id) / f"{stem}.csv"
