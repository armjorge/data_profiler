"""Discover installed ODBC drivers and DSNs from the host."""

from __future__ import annotations

import os
import platform
import re
from pathlib import Path

_SECTION = re.compile(r"^\[([^\]]+)\]\s*$")


def _parse_ini_sections(path: Path) -> list[str]:
    if not path.is_file():
        return []
    names: list[str] = []
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    for line in text.splitlines():
        match = _SECTION.match(line.strip())
        if match:
            name = match.group(1).strip()
            if name and name.lower() != "odbc":
                names.append(name)
    return names


def _unix_ini_paths(kind: str) -> list[Path]:
    """kind is 'odbcinst.ini' (drivers) or 'odbc.ini' (DSNs)."""
    home = Path.home()
    paths: list[Path] = [home / f".{kind}"]
    sysini = os.environ.get("ODBCSYSINI")
    if sysini:
        paths.append(Path(sysini) / kind)
    odbcini = os.environ.get("ODBCINI") if kind == "odbc.ini" else None
    if odbcini:
        paths.insert(0, Path(odbcini))
    for base in ("/opt/homebrew/etc", "/usr/local/etc", "/etc"):
        paths.append(Path(base) / kind)
    # de-dupe preserving order
    seen: set[str] = set()
    unique: list[Path] = []
    for path in paths:
        key = str(path.resolve()) if path.exists() else str(path)
        if key not in seen:
            seen.add(key)
            unique.append(path)
    return unique


def list_odbc_drivers() -> list[str]:
    """Installed driver names (odbcinst.ini on Unix; pyodbc on Windows/all)."""
    names: list[str] = []
    if platform.system() != "Windows":
        for path in _unix_ini_paths("odbcinst.ini"):
            names.extend(_parse_ini_sections(path))
    try:
        import pyodbc

        names.extend(pyodbc.drivers())
    except Exception:
        pass
    return sorted(set(names), key=str.lower)


def list_odbc_dsns() -> list[str]:
    """Configured DSN names from odbc.ini (Unix) when available."""
    names: list[str] = []
    if platform.system() != "Windows":
        for path in _unix_ini_paths("odbc.ini"):
            names.extend(_parse_ini_sections(path))
    else:
        try:
            import winreg  # type: ignore[import-not-found]

            for hive, path in (
                (winreg.HKEY_CURRENT_USER, r"SOFTWARE\ODBC\ODBC.INI\ODBC Data Sources"),
                (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\ODBC\ODBC.INI\ODBC Data Sources"),
                (
                    winreg.HKEY_LOCAL_MACHINE,
                    r"SOFTWARE\WOW6432Node\ODBC\ODBC.INI\ODBC Data Sources",
                ),
            ):
                try:
                    key = winreg.OpenKey(hive, path)
                except OSError:
                    continue
                index = 0
                while True:
                    try:
                        name, _, _ = winreg.EnumValue(key, index)
                        names.append(name)
                        index += 1
                    except OSError:
                        break
                winreg.CloseKey(key)
        except Exception:
            pass
    return sorted(set(names), key=str.lower)
