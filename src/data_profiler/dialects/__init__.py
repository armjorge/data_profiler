"""Registry of SQL languages. Each language lives in its own folder here."""

from __future__ import annotations

from data_profiler.dialects.base import MODES, Dialect, Mode
from data_profiler.dialects.duckdb import DuckDBDialect
from data_profiler.dialects.redshift import RedshiftDialect
from data_profiler.dialects.snowflake import SnowflakeDialect

PROVIDERS: tuple[str, ...] = ("snowflake", "duckdb", "postgresql", "redshift")

_DIALECTS: dict[str, Dialect] = {
    dialect.name: dialect
    for dialect in (SnowflakeDialect(), DuckDBDialect(), RedshiftDialect())
}

PROVIDER_LABELS = {
    "snowflake": "Snowflake",
    "duckdb": "DuckDB",
    "postgresql": "PostgreSQL",
    "redshift": "Redshift",
}


class UnsupportedProviderError(ValueError):
    pass


def supported_providers() -> tuple[str, ...]:
    return tuple(_DIALECTS)


def get_dialect(provider: str) -> Dialect:
    key = (provider or "").strip().lower()
    if key in _DIALECTS:
        return _DIALECTS[key]
    label = PROVIDER_LABELS.get(key, provider)
    supported = " and ".join(PROVIDER_LABELS[name] for name in _DIALECTS)
    raise UnsupportedProviderError(
        f"{label} cannot generate SQL yet. Supported languages: {supported}."
    )


__all__ = [
    "MODES",
    "PROVIDERS",
    "PROVIDER_LABELS",
    "Dialect",
    "Mode",
    "UnsupportedProviderError",
    "get_dialect",
    "supported_providers",
]
