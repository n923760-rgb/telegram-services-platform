"""Read back builder-owned PDF table workbooks before customer delivery."""

from dataclasses import dataclass
from io import BytesIO

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter


@dataclass(frozen=True)
class SheetEvidence:
    name: str
    title: str
    note: str
    columns: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]


def _literal(cell, value):
    # openpyxl serializes an explicit empty string as an empty inline string.
    if value == "":
        return cell.value in (None, "") and cell.data_type != "f"
    return cell.data_type == "s" and cell.value == value


def validate_content(content: bytes, expected: list[SheetEvidence]) -> bytes:
    """Reject missing, changed or executable cell content and broken table associations."""
    book = load_workbook(BytesIO(content))
    try:
        if book.sheetnames != [item.name for item in expected]:
            raise ValueError("generated PDF table workbook sheet mismatch")
        for item in expected:
            sheet = book[item.name]
            name = item.name + "Records"
            last = get_column_letter(len(item.columns))
            ref = f"A3:{last}{len(item.rows) + 3}"
            if (
                sheet.max_row != len(item.rows) + 3
                or sheet.max_column != len(item.columns)
                or sheet.sheet_state != "visible"
                or {str(area) for area in sheet.merged_cells.ranges}
                != {f"A1:{last}1", f"A2:{last}2"}
                or set(sheet.tables) != {name}
                or not _literal(sheet["A1"], item.title)
                or not _literal(sheet["A2"], item.note)
            ):
                raise ValueError("generated PDF table workbook sheet metadata mismatch")
            table = sheet.tables[name]
            if (
                table.ref != ref
                or table.autoFilter is None
                or table.autoFilter.ref != ref
                or tuple(column.name for column in table.tableColumns) != item.columns
                or any(
                    column.calculatedColumnFormula is not None
                    or column.totalsRowFormula is not None
                    for column in table.tableColumns
                )
            ):
                raise ValueError("generated PDF table workbook native table mismatch")
            for r, row in enumerate((item.columns, *item.rows), 3):
                for c, value in enumerate(row, 1):
                    cell = sheet.cell(r, c)
                    if not _literal(cell, value) or cell.number_format != "@":
                        raise ValueError("generated PDF table workbook cell mismatch")
            if any(cell.data_type == "f" or cell.hyperlink for row in sheet for cell in row):
                raise ValueError("generated PDF table workbook executable cell")
        return content
    finally:
        book.close()
