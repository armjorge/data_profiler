"""Case 4: run generated SQL through ODBC and keep each result as CSV."""

from __future__ import annotations

import csv
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FuturesTimeout
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterable, Mapping, Protocol, Sequence

from data_profiler.dialects import Mode
from data_profiler.profiling import PROFILE_SQL_DIR, model_folder

_SECRET_KEYS = r"(PWD|PASSWORD|TOKEN|MOTHERDUCK_TOKEN|PRIV_KEY_FILE_PWD|AUTHENTICATOR_TOKEN)"
_SECRET_PATTERN = re.compile(rf"({_SECRET_KEYS}\s*=\s*)([^;'\"\s]+)", re.IGNORECASE)

DEFAULT_QUERY_TIMEOUT_SECONDS = 900
ENV_CONNECTION_ID = "env"
TIMEOUT_ENV = "odbc_query_timeout_seconds"


class ExecutionSetupError(RuntimeError):
    pass


class Cursor(Protocol):
    description: Sequence[Sequence[object]] | None

    def execute(self, sql: str) -> object: ...

    def fetchall(self) -> list[Sequence[object]]: ...


class Connection(Protocol):
    def cursor(self) -> Cursor: ...

    def close(self) -> None: ...


@dataclass
class FileResult:
    sql_file: Path
    csv_file: Path | None
    seconds: float
    rows: int = 0
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None


@dataclass
class RunSummary:
    results: list[FileResult] = field(default_factory=list)

    @property
    def succeeded(self) -> int:
        return sum(result.ok for result in self.results)

    @property
    def failed(self) -> int:
        return sum(not result.ok for result in self.results)


def setting_name(provider: str) -> str:
    return f"odbc_{provider.strip().lower()}"


def normalize_dsn_or_conn(value: str) -> str:
    setting = (value or "").strip()
    if not setting:
        raise ExecutionSetupError("DSN name or connection string is empty.")
    return setting if "=" in setting else f"DSN={setting}"


def connection_string(provider: str, env: Mapping[str, str] | None = None) -> str:
    values = os.environ if env is None else env
    name = setting_name(provider)
    setting = (values.get(name) or values.get(name.upper()) or "").strip()
    if not setting:
        raise ExecutionSetupError(
            f"No ODBC setting for {provider}. Set {name} in .env or the terminal "
            f"to a DSN name or a full ODBC connection string, or pick a catalog ODBC connection."
        )
    return normalize_dsn_or_conn(setting)


def resolve_connection_string(
    provider: str,
    *,
    dsn_or_conn: str | None = None,
    env: Mapping[str, str] | None = None,
) -> str:
    """Prefer an explicit catalog DSN/string; otherwise fall back to env."""
    if dsn_or_conn and dsn_or_conn.strip():
        return normalize_dsn_or_conn(dsn_or_conn)
    return connection_string(provider, env)


def connection_dir_name(connection_id: str | None) -> str:
    token = (connection_id or ENV_CONNECTION_ID).strip() or ENV_CONNECTION_ID
    safe = re.sub(r"[^A-Za-z0-9._-]+", "_", token)
    return f"conn_{safe}"


def default_query_timeout_seconds(env: Mapping[str, str] | None = None) -> int:
    values = os.environ if env is None else env
    raw = (values.get(TIMEOUT_ENV) or values.get(TIMEOUT_ENV.upper()) or "").strip()
    if not raw:
        return DEFAULT_QUERY_TIMEOUT_SECONDS
    try:
        return max(1, int(raw))
    except ValueError:
        return DEFAULT_QUERY_TIMEOUT_SECONDS


def mask_secrets(text: str, secrets: Iterable[str] = ()) -> str:
    masked = _SECRET_PATTERN.sub(lambda match: match.group(1) + "***", text)
    for secret in secrets:
        if secret and len(secret) >= 4:
            masked = masked.replace(secret, "***")
    return masked


def _secret_values(conn_str: str) -> list[str]:
    return [match.group(3) for match in _SECRET_PATTERN.finditer(conn_str)]


def odbc_connect(conn_str: str) -> Connection:
    import pyodbc

    return pyodbc.connect(conn_str, autocommit=True)


def result_folder(
    model_name: str,
    mode: Mode,
    root: Path | None = None,
    *,
    connection_id: str | None = None,
) -> Path:
    base = model_folder(model_name, root)
    scoped = base / connection_dir_name(connection_id) / f"data_profile_odbc_{mode}"
    if connection_id is None:
        legacy = base / f"data_profile_odbc_{mode}"
        if legacy.exists() and not scoped.exists():
            return legacy
    return scoped


def sql_files(model_name: str, mode: Mode, root: Path | None = None) -> list[Path]:
    folder = model_folder(model_name, root) / PROFILE_SQL_DIR
    pattern = re.compile(rf"^[a-z0-9]+_{mode}_[0-9a-f]+\.sql$")
    return sorted(path for path in folder.glob("*.sql") if pattern.match(path.name))


def pending_sql_files(sql_paths: Sequence[Path], result_dir: Path) -> list[Path]:
    """SQL files with no CSV, or whose SQL is newer than the matching CSV."""
    pending = []
    for path in sql_paths:
        csv_path = result_dir / f"{path.stem}.csv"
        if not csv_path.exists():
            pending.append(path)
            continue
        if path.stat().st_mtime > csv_path.stat().st_mtime:
            pending.append(path)
    return pending


def _write_csv(path: Path, columns: Sequence[str], rows: Sequence[Sequence[object]]) -> None:
    temporary = path.with_suffix(".csv.tmp")
    with temporary.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(columns)
        writer.writerows(rows)
    temporary.replace(path)


def _run_one_query(
    connection: Connection, sql: str
) -> tuple[list[str], list[tuple[object, ...]]]:
    cursor = connection.cursor()
    cursor.execute(sql)
    if cursor.description is None:
        raise RuntimeError("The statement returned no result set.")
    columns = [str(column[0]).lower() for column in cursor.description]
    rows = [tuple(row) for row in cursor.fetchall()]
    return columns, rows


def run_files(
    files: Sequence[Path],
    out_dir: Path,
    connect: Callable[[], Connection],
    secrets: Iterable[str] = (),
    on_progress: Callable[[int, int, FileResult], None] | None = None,
    timeout_seconds: int | None = None,
) -> RunSummary:
    """Run files one at a time. A failing or timed-out file writes no CSV; the run continues."""
    out_dir.mkdir(parents=True, exist_ok=True)
    secret_list = list(secrets)
    limit = DEFAULT_QUERY_TIMEOUT_SECONDS if timeout_seconds is None else max(1, int(timeout_seconds))
    summary = RunSummary()
    try:
        connection = connect()
    except Exception as error:
        message = mask_secrets(f"Connection failed: {error}", secret_list)
        for path in files:
            summary.results.append(FileResult(path, None, 0.0, error=message))
        return summary

    try:
        for index, path in enumerate(files, start=1):
            started = time.perf_counter()
            csv_path = out_dir / f"{path.stem}.csv"
            try:
                sql = path.read_text(encoding="utf-8")
                with ThreadPoolExecutor(max_workers=1) as pool:
                    future = pool.submit(_run_one_query, connection, sql)
                    try:
                        columns, rows = future.result(timeout=limit)
                    except FuturesTimeout:
                        raise TimeoutError(f"Query timed out after {limit}s") from None
                _write_csv(csv_path, columns, rows)
                result = FileResult(path, csv_path, time.perf_counter() - started, len(rows))
            except Exception as error:
                result = FileResult(
                    path,
                    None,
                    time.perf_counter() - started,
                    error=mask_secrets(str(error), secret_list),
                )
            summary.results.append(result)
            if on_progress:
                on_progress(index, len(files), result)
    finally:
        connection.close()
    return summary


def run_with_odbc(
    files: Sequence[Path],
    out_dir: Path,
    provider: str,
    env: Mapping[str, str] | None = None,
    on_progress: Callable[[int, int, FileResult], None] | None = None,
    *,
    dsn_or_conn: str | None = None,
    timeout_seconds: int | None = None,
) -> RunSummary:
    conn_str = resolve_connection_string(provider, dsn_or_conn=dsn_or_conn, env=env)
    timeout = (
        default_query_timeout_seconds(env) if timeout_seconds is None else timeout_seconds
    )
    return run_files(
        files,
        out_dir,
        lambda: odbc_connect(conn_str),
        secrets=_secret_values(conn_str),
        on_progress=on_progress,
        timeout_seconds=timeout,
    )
