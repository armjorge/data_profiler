"""Export and import the live Data model view (details + relationships) as xlsx."""

from __future__ import annotations

from dataclasses import dataclass, field
from io import BytesIO
from typing import Sequence

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font

from data_profiler.catalog.details import DetailRow
from data_profiler.catalog.relations import Link, Reference
from data_profiler.catalog.template import TemplateError, parse_bool, read_template
from data_profiler.tables import TablePathError, parse_table_path

DETAILS_SHEET = "details"
RELATIONSHIPS_SHEET = "relationships"

DETAILS_HEADERS = (
    "database",
    "schema",
    "table",
    "table_path",
    "column_name",
    "column_description",
    "column_type",
    "is_pk",
    "is_fk",
    "reference",
)
RELATIONSHIP_HEADERS = (
    "relationship_id",
    "pair_order",
    "from_table",
    "from_column",
    "to_table",
    "to_column",
)
_PATH_FIELDS = ("database", "schema", "table", "table_path")


@dataclass
class ExportLinks:
    """Pairs ready to import through `import_references` after details exist."""

    references: list[Reference] = field(default_factory=list)
    rejected: list[tuple[int, str]] = field(default_factory=list)


@dataclass
class ExchangeImport:
    details: list[DetailRow] = field(default_factory=list)
    detail_rejected: list[tuple[int, str]] = field(default_factory=list)
    links: ExportLinks = field(default_factory=ExportLinks)


def _text(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def visible_links(details: Sequence[DetailRow], links: Sequence[Link]) -> list[Link]:
    """Keep relationships whose both ends are in the visible detail set."""
    keys = {row.attribute_pk for row in details}
    return [
        link
        for link in links
        if link.source.attribute_pk in keys and link.target.attribute_pk in keys
    ]


def build_export(
    details: Sequence[DetailRow],
    links: Sequence[Link],
    references: dict[str, list[str]] | None = None,
) -> bytes:
    refs = {key: list(values) for key, values in (references or {}).items()}
    for link in links:
        if link.source.attribute_pk:
            refs.setdefault(link.source.attribute_pk, [])
            if link.target.label not in refs[link.source.attribute_pk]:
                refs[link.source.attribute_pk].append(link.target.label)

    workbook = Workbook()
    details_sheet = workbook.active
    details_sheet.title = DETAILS_SHEET
    details_sheet.append(list(DETAILS_HEADERS))
    for cell in details_sheet[1]:
        cell.font = Font(bold=True)
    for row in details:
        key = row.attribute_pk or ""
        details_sheet.append(
            [
                row.database_name,
                row.schema_name,
                row.table_name,
                row.ref.full_path,
                row.column_name,
                row.column_description,
                row.column_type,
                bool(row.is_pk),
                key in refs,
                ", ".join(refs.get(key, [])) or None,
            ]
        )

    relationships_sheet = workbook.create_sheet(RELATIONSHIPS_SHEET)
    relationships_sheet.append(list(RELATIONSHIP_HEADERS))
    for cell in relationships_sheet[1]:
        cell.font = Font(bold=True)
    for link in visible_links(details, links):
        relationships_sheet.append(
            [
                link.relationship_id,
                link.pair_order,
                link.source.ref.full_path,
                link.source.column_name,
                link.target.ref.full_path,
                link.target.column_name,
            ]
        )

    buffer = BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def _resolve_table_ref(record: dict, headers: list[str]):
    table_path = _text(record.get("table_path"))
    if table_path:
        return parse_table_path(table_path)
    table = record.get("table")
    database = record.get("database")
    schema = record.get("schema")
    legacy = "table_path" not in headers and "database" not in headers
    if legacy:
        return parse_table_path(table)
    if _text(table) is None:
        raise TablePathError("table is required")
    return parse_table_path(table, database, schema)


def _read_details_sheet(sheet) -> tuple[list[DetailRow], list[tuple[int, str]]]:
    rows = sheet.iter_rows(values_only=True)
    header_row = next(rows, None)
    if header_row is None:
        raise TemplateError("The details sheet is empty.")
    headers = [(_text(value) or "").lower() for value in header_row]
    if "column_name" not in headers:
        raise TemplateError("Details sheet needs column_name.")
    if "table" not in headers and "table_path" not in headers:
        raise TemplateError("Details sheet needs table or table_path.")
    known = set(DETAILS_HEADERS) | set(_PATH_FIELDS)
    index = {name: headers.index(name) for name in known if name in headers}
    details: list[DetailRow] = []
    rejected: list[tuple[int, str]] = []
    for row_number, values in enumerate(rows, start=2):
        record = {
            name: (values[position] if position < len(values) else None)
            for name, position in index.items()
        }
        if all(_text(value) is None for value in record.values()):
            continue
        if _text(record.get("column_name")) is None:
            rejected.append((row_number, "column_name is required"))
            continue
        try:
            ref = _resolve_table_ref(record, headers)
            is_pk = parse_bool(record.get("is_pk"))
        except (TablePathError, ValueError) as error:
            rejected.append((row_number, str(error)))
            continue
        details.append(
            DetailRow(
                database_name=ref.database,
                schema_name=ref.schema,
                table_name=ref.table,
                column_name=_text(record.get("column_name")),
                column_description=_text(record.get("column_description")),
                column_type=_text(record.get("column_type")),
                is_pk=is_pk,
            )
        )
    return details, rejected


def _read_relationship_sheet(sheet) -> ExportLinks:
    rows = sheet.iter_rows(values_only=True)
    header_row = next(rows, None)
    if header_row is None:
        return ExportLinks()
    headers = [(_text(value) or "").lower() for value in header_row]
    required = ("from_table", "from_column", "to_table", "to_column")
    missing = [name for name in required if name not in headers]
    if missing:
        raise TemplateError(f"Relationships sheet missing headers: {', '.join(missing)}.")
    index = {name: headers.index(name) for name in RELATIONSHIP_HEADERS if name in headers}
    result = ExportLinks()
    for row_number, values in enumerate(rows, start=2):
        record = {
            name: (values[position] if position < len(values) else None)
            for name, position in index.items()
        }
        if all(_text(value) is None for value in record.values()):
            continue
        from_table = _text(record.get("from_table"))
        from_column = _text(record.get("from_column"))
        to_table = _text(record.get("to_table"))
        to_column = _text(record.get("to_column"))
        if not from_table or not from_column or not to_table or not to_column:
            result.rejected.append((row_number, "from/to table and column are required"))
            continue
        try:
            source_ref = parse_table_path(from_table)
        except TablePathError as error:
            result.rejected.append((row_number, str(error)))
            continue
        source = DetailRow(
            database_name=source_ref.database,
            schema_name=source_ref.schema,
            table_name=source_ref.table,
            column_name=from_column,
        )
        result.references.append(Reference(row_number, source, to_table, to_column))
    return result


def read_export(
    content: bytes,
    *,
    import_details: bool = True,
    import_relationships: bool = True,
) -> ExchangeImport:
    try:
        workbook = load_workbook(BytesIO(content), read_only=True, data_only=True)
    except Exception as error:
        raise TemplateError(f"The file is not a readable xlsx workbook: {error}") from error

    result = ExchangeImport()
    has_export_shape = DETAILS_SHEET in workbook.sheetnames

    if not has_export_shape:
        imported = read_template(content)
        if import_details:
            result.details = imported.rows
            result.detail_rejected = imported.rejected
        if import_relationships:
            result.links.references = list(imported.references)
        return result

    if import_details:
        result.details, result.detail_rejected = _read_details_sheet(workbook[DETAILS_SHEET])
    if import_relationships and RELATIONSHIPS_SHEET in workbook.sheetnames:
        result.links = _read_relationship_sheet(workbook[RELATIONSHIPS_SHEET])
    return result
