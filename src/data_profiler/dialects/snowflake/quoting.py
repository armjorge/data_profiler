"""Snowflake identifier quoting.

Snowflake folds unquoted names to upper case, so quoting a plain lower-case name
would stop it matching an upper-case object. Names are left bare when Snowflake
would resolve them the same way and quoted otherwise.
"""

from __future__ import annotations

import re

from data_profiler.tables import TableRef

RESERVED = frozenset(
    """
    ACCOUNT ALL ALTER AND ANY AS BETWEEN BY CASE CAST CHECK COLUMN CONNECT CONNECTION
    CONSTRAINT CREATE CROSS CURRENT CURRENT_DATE CURRENT_TIME CURRENT_TIMESTAMP
    CURRENT_USER DATABASE DELETE DISTINCT DROP ELSE EXISTS FALSE FOLLOWING FOR FROM
    FULL GRANT GROUP GSCLUSTER HAVING ILIKE IN INCREMENT INNER INSERT INTERSECT INTO
    IS ISSUE JOIN LATERAL LEFT LIKE LOCALTIME LOCALTIMESTAMP MINUS NATURAL NOT NULL
    OF ON OR ORDER ORGANIZATION QUALIFY REGEXP REVOKE RIGHT RLIKE ROW ROWS SAMPLE
    SCHEMA SELECT SET SOME START TABLE TABLESAMPLE THEN TO TRIGGER TRUE TRY_CAST
    UNION UNIQUE UPDATE USING VALUES VIEW WHEN WHENEVER WHERE WINDOW WITH
    """.split()
)

_BARE = re.compile(r"^[A-Za-z_][A-Za-z0-9_$]*$")


def quote_identifier(name: str) -> str:
    single_case = name == name.upper() or name == name.lower()
    if _BARE.match(name) and single_case and name.upper() not in RESERVED:
        return name
    return '"' + name.replace('"', '""') + '"'


def quote_alias(name: str) -> str:
    """Result column names stay lower case so every CSV header looks the same."""
    return '"' + name.replace('"', '""') + '"'


def qualified_name(ref: TableRef) -> str:
    return ".".join(quote_identifier(part) for part in ref.parts)
