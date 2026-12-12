"""Native source references stay inside each sortable record; raw source stays separate."""

from copy import copy
from datetime import datetime
from decimal import Decimal
from io import BytesIO

from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table as ExcelTable
from openpyxl.worksheet.table import TableStyleInfo

from app.builders import excel
from app.builders.direction import is_rtl
from app.builders.quality import validate
from app.builders.schema import Table
from app.builders.word import INLINE_LTR
from app.core.i18n import tr


def _source_parts(line):
    # Keep each regular-sized date or contact in a single readable cell.
    # For unusually long tokens the per-cell size limit still takes priority.
    max_length = 240
    tokens = [match.span() for match in INLINE_LTR.finditer(line) if len(match[0]) <= max_length]
    start = 0
    while start < len(line):
        end = min(start + max_length, len(line))
        split = next((left for left, right in tokens if start < left < end < right), end)
        yield line[start:split]
        start = split


def _language_and_columns(table):
    language = "ar" if is_rtl(" ".join([table.title, *table.columns])) else "en"
    header = tr("excel_source_reference", language)
    columns = [*table.columns]
    while header.casefold() in {name.casefold() for name in columns}:
        header += "_"
    return language, [*columns, header]


def _quote_format(quote, kind):
    literal = quote[:-1] if kind == "percent" else quote
    precision = max(0, -Decimal(literal).as_tuple().exponent)
    return (
        ("0" if kind == "percent" else "#,##0")
        + ("." + "0" * precision if precision else "")
        + ("%" if kind == "percent" else "")
    )


def _source_rows(lines):
    rows = []
    for i, line in enumerate(lines, 1):
        parts = list(_source_parts(line))
        for j, part in enumerate(parts, 1):
            visible = (
                INLINE_LTR.sub(lambda match: "\u2066" + match[0] + "\u2069", part)
                if excel._reading_rtl(part)
                else part
            )
            rows.append((f"L{i:03d}", f"{j}/{len(parts)}", part, visible))
    return rows


def _cell_matches(cell, expected, kind=None, quote=None):
    if expected is None:
        return cell.value is None and cell.data_type != "f"
    if kind == "date":
        return (
            cell.data_type == "d"
            and cell.value == datetime.fromisoformat(expected)
            and cell.number_format == "yyyy-mm-dd"
        )
    if isinstance(expected, bool):
        return cell.data_type == "b" and cell.value is expected
    if type(expected) in (int, float):
        return (
            cell.data_type == "n"
            and type(cell.value) in (int, float)
            and Decimal(str(cell.value)) == Decimal(str(expected))
            and (quote is None or cell.number_format == _quote_format(quote, kind))
        )
    return cell.data_type == "s" and cell.value == expected


def _table_matches(sheet, name, headers, rows):
    ref = f"A3:{get_column_letter(len(headers))}{rows + 3}"
    return (
        sheet.max_row == rows + 3
        and sheet.max_column == len(headers)
        and set(sheet.tables) == {name}
        and sheet.sheet_state == "visible"
        and not any(d.hidden for d in sheet.row_dimensions.values())
        and {k for k, d in sheet.column_dimensions.items() if d.hidden}
        == ({"C"} if name == "SourceLines" and len(headers) == 4 else set())
        and sheet.tables[name].ref == ref
        and sheet.tables[name].autoFilter is not None
        and sheet.tables[name].autoFilter.ref.replace("$", "") == ref
        and not sheet.tables[name].autoFilter.filterColumn
        and sheet.auto_filter.ref is None
        and [column.name for column in sheet.tables[name].tableColumns] == headers
        and all(_cell_matches(sheet.cell(3, i), header) for i, header in enumerate(headers, 1))
    )


def inspect_source_workbook(content, table, lines, row_ids, quotes):
    """Verify the generated editable workbook against the approved data and literal source."""
    book = load_workbook(BytesIO(validate(content, "xlsx")))
    try:
        if book.sheetnames != ["Data", "Source"]:
            return False
        language, headers = _language_and_columns(table)
        data, source = book["Data"], book["Source"]
        if not _cell_matches(data["A1"], table.title) or not _table_matches(
            data, "Records", headers, len(table.rows)
        ):
            return False
        for r, (row, row_id, row_quotes) in enumerate(
            zip(table.rows, row_ids, quotes, strict=True), 4
        ):
            if not _cell_matches(data.cell(r, len(headers)), f"L{row_id:03d}"):
                return False
            for c, (value, quote) in enumerate(zip(row, row_quotes, strict=True), 1):
                kind = table.column_formats[c - 1].kind if table.column_formats else "number"
                if not _cell_matches(data.cell(r, c), value, kind, quote):
                    return False
        source_rows = _source_rows(lines)
        mixed = any(raw != visible for _, _, raw, visible in source_rows)
        source_headers = [
            tr("excel_source_reference", language),
            tr("excel_source_part", language),
            tr("excel_source_text", language),
        ] + ([tr("excel_source_display_text", language)] if mixed else [])
        if not _cell_matches(
            source["A1"], tr("excel_source_title", language)
        ) or not _table_matches(source, "SourceLines", source_headers, len(source_rows)):
            return False
        for r, row in enumerate(source_rows, 4):
            for c, value in enumerate(row if mixed else row[:3], 1):
                if not _cell_matches(source.cell(r, c), value):
                    return False
        return not any(
            cell.data_type == "f" or cell.hyperlink
            for sheet in book
            for row in sheet
            for cell in row
        )
    finally:
        book.close()


def build(table, lines, row_ids, quotes):
    if not 1 <= len(lines) <= 200 or any(len(line) > 4000 for line in lines):
        raise ValueError("source line limits")
    if len(row_ids) != len(table.rows) or len(quotes) != len(table.rows):
        raise ValueError("source row limits")
    if row_ids != sorted(set(row_ids)) or any(not 1 <= i <= len(lines) for i in row_ids):
        raise ValueError("source row IDs")
    language, columns = _language_and_columns(table)
    formats = [fmt.model_dump() for fmt in table.column_formats]
    augmented = Table.model_validate(
        {
            "title": table.title,
            "columns": columns,
            "rows": [row + [f"L{i:03d}"] for row, i in zip(table.rows, row_ids, strict=True)],
            "column_formats": formats + [{"kind": "text"}] if formats else [],
        }
    )
    book = load_workbook(BytesIO(excel.build(augmented)))
    data = book.active
    for row in data.iter_rows(min_row=4):
        for cell in row:
            alignment = copy(cell.alignment)
            alignment.indent = 1
            alignment.vertical = "center"
            if cell.column == len(augmented.columns):
                alignment.horizontal = "center"
                alignment.indent = 0
            cell.alignment = alignment
    for letter in data.column_dimensions:
        data.column_dimensions[letter].width = min(60, data.column_dimensions[letter].width + 2)
    for r, source_quotes in enumerate(quotes, 4):
        if len(source_quotes) != len(table.columns):
            raise ValueError("source quote columns")
        for c, quote in enumerate(source_quotes, 1):
            cell = data.cell(r, c)
            kind = table.column_formats[c - 1].kind if table.column_formats else "number"
            original = table.rows[r - 4][c - 1]
            if isinstance(original, str) and kind != "date":
                # Explicit literal cell type replaces the legacy visible apostrophe escape.
                cell.value = original
                cell.data_type = "s"
            if quote is None or type(cell.value) not in (int, float):
                continue
            cell.number_format = _quote_format(quote, kind)
            letter = get_column_letter(c)
            data.column_dimensions[letter].width = min(
                60, max(data.column_dimensions[letter].width, excel._display_width(quote) + 2)
            )
    excel.configure_print(data)
    source_rows = _source_rows(lines)
    mixed = any(raw != visible for _, _, raw, visible in source_rows)
    last_column = "D" if mixed else "C"
    source = book.create_sheet("Source")
    source.sheet_view.showGridLines = False
    source.sheet_view.rightToLeft = excel._reading_rtl(" ".join(lines))
    source.append([tr("excel_source_title", language), "", ""])
    source["A1"].font = Font(name="DejaVu Sans", size=16, bold=True)
    source["A1"].alignment = Alignment(
        horizontal="right" if source.sheet_view.rightToLeft else "left", vertical="center"
    )
    source.row_dimensions[1].height = 36
    source.merge_cells(f"A1:{last_column}1")
    source.append([])
    if mixed:
        source["A2"] = tr("excel_source_display_note", language)
        source.merge_cells("A2:D2")
        source["A2"].alignment = Alignment(
            horizontal="right" if language == "ar" else "left",
            readingOrder=2 if language == "ar" else 1,
            wrap_text=True,
        )
        source.row_dimensions[2].height = 32
    source.append(
        [
            tr("excel_source_reference", language),
            tr("excel_source_part", language),
            tr("excel_source_text", language),
        ]
        + ([tr("excel_source_display_text", language)] if mixed else [])
    )
    for row in source_rows:
        source.append(row if mixed else row[:3])
    source.column_dimensions["A"].width = 20
    source.column_dimensions["B"].width = 10
    source.column_dimensions["C"].width = 76
    if mixed:
        source.column_dimensions["C"].hidden = True
        source.column_dimensions["D"].width = 76
    for row in source.iter_rows(min_row=3):
        for cell in row:
            reading_text = row[2].value if cell.column == 4 and cell.row > 3 else cell.value
            rtl = excel._reading_rtl(str(reading_text))
            cell.data_type = "s"
            cell.number_format = "@"
            cell.font = excel.HEADER_FONT if cell.row == 3 else excel.BODY_FONT
            cell.alignment = Alignment(
                horizontal="center" if cell.column < 3 else "right" if rtl else "left",
                vertical="center",
                indent=0 if cell.column < 3 else 1,
                wrap_text=True,
                readingOrder=2 if rtl else 1,
            )
            if cell.row == 3:
                cell.fill = excel.HEADER_FILL
        source.row_dimensions[row[0].row].height = max(
            36 if row[0].row == 3 else 22,
            16 * max(excel._wrapped_lines(row[0].value, 20), excel._wrapped_lines(row[2].value, 76))
            + 6,
        )
    source.freeze_panes = "B4"
    native = ExcelTable(displayName="SourceLines", ref=f"A3:{last_column}{source.max_row}")
    native.tableStyleInfo = TableStyleInfo(name="TableStyleMedium4", showRowStripes=True)
    source.add_table(native)
    source.print_title_rows = "1:3"
    source.print_area = f"A1:{last_column}{source.max_row}"
    excel.configure_print(source)
    result = BytesIO()
    book.save(result)
    return validate(result.getvalue(), "xlsx")
