"""The xlsx template users fill instead of the old Excel sheet."""

from __future__ import annotations

from dataclasses import dataclass, field
from io import BytesIO

from openpyxl import Workbook, load_workbook
from openpyxl.comments import Comment
from openpyxl.styles import Font, PatternFill

from data_profiler.catalog.details import DetailRow
from data_profiler.catalog.relations import Reference
from data_profiler.tables import TablePathError, parse_table_path

TEMPLATE_HEADERS = (
    "table",
    "database",
    "schema",
    "column_name",
    "column_description",
    "column_type",
    "is_pk",
    "is_fk",
    "reference_table",
    "reference_column",
)
REQUIRED_HEADERS = ("table", "column_name")

_TRUE = {"true", "1", "yes", "si", "sí", "y", "t", "x"}
_FALSE = {"false", "0", "no", "n", "f"}


class TemplateError(ValueError):
    pass


@dataclass
class ImportResult:
    rows: list[DetailRow] = field(default_factory=list)
    rejected: list[tuple[int, str]] = field(default_factory=list)
    references: list[Reference] = field(default_factory=list)


def build_template() -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "data_model_details"
    sheet.append(list(TEMPLATE_HEADERS))
    required_font = Font(bold=True, color="FFFFFF")
    required_fill = PatternFill("solid", fgColor="C0392B")
    for cell in sheet[1]:
        cell.font = Font(bold=True)
        if cell.value in REQUIRED_HEADERS:
            cell.font = required_font
            cell.fill = required_fill
            cell.comment = Comment("Required", "data_profiler")
        sheet.column_dimensions[cell.column_letter].width = max(14, len(str(cell.value)) + 4)
    sheet.freeze_panes = "A2"
    buffer = BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def parse_bool(value: object) -> bool | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    text = str(value).strip().lower()
    if not text:
        return None
    if text in _TRUE:
        return True
    if text in _FALSE:
        return False
    raise ValueError(f"'{value}' is not true or false")


def _text(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def read_template(content: bytes) -> ImportResult:
    try:
        workbook = load_workbook(BytesIO(content), read_only=True, data_only=True)
    except Exception as error:
        raise TemplateError(f"The file is not a readable xlsx workbook: {error}") from error
    sheet = workbook.active
    rows = sheet.iter_rows(values_only=True)
    header_row = next(rows, None)
    if header_row is None:
        raise TemplateError("The workbook is empty.")
    headers = [(_text(value) or "").lower() for value in header_row]
    missing = [name for name in REQUIRED_HEADERS if name not in headers]
    if missing:
        raise TemplateError(f"Missing required headers: {', '.join(missing)}.")
    index = {name: headers.index(name) for name in TEMPLATE_HEADERS if name in headers}

    result = ImportResult()
    for row_number, values in enumerate(rows, start=2):
        record = {
            name: (values[position] if position < len(values) else None)
            for name, position in index.items()
        }
        if all(_text(value) is None for value in record.values()):
            continue
        if _text(record.get("table")) is None:
            result.rejected.append((row_number, "table is required"))
            continue
        if _text(record.get("column_name")) is None:
            result.rejected.append((row_number, "column_name is required"))
            continue
        try:
            ref = parse_table_path(record.get("table"), record.get("database"), record.get("schema"))
            is_pk = parse_bool(record.get("is_pk"))
            is_fk = parse_bool(record.get("is_fk"))
        except (TablePathError, ValueError) as error:
            result.rejected.append((row_number, str(error)))
            continue
        row = DetailRow(
            database_name=ref.database,
            schema_name=ref.schema,
            table_name=ref.table,
            column_name=_text(record.get("column_name")),
            column_description=_text(record.get("column_description")),
            column_type=_text(record.get("column_type")),
            is_pk=is_pk,
        )
        result.rows.append(row)
        reference_table = _text(record.get("reference_table"))
        reference_column = _text(record.get("reference_column"))
        if is_fk or (is_fk is None and (reference_table or reference_column)):
            result.references.append(Reference(row_number, row, reference_table, reference_column))
    return result
