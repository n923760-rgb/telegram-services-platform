"""Bounded native grouping of validated CSV records, without inferred numeric columns."""

import re
import unicodedata
from dataclasses import dataclass
from decimal import Decimal
from io import BytesIO

from openpyxl import load_workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.chart.data_source import AxDataSource, StrRef
from openpyxl.styles import Alignment

from app.builders import csv_review, excel
from app.builders.quality import validate

NUMBER = re.compile(r"-?(?:0|[1-9][0-9]{0,7})(?:\.[0-9]{1,3})?")


@dataclass(frozen=True)
class Group:
    label: str
    count: int
    total_milli: int


def _label(value):
    return (
        isinstance(value, str)
        and 1 <= len(value) <= 80
        and value == value.strip()
        and not value.startswith(("=", "+", "-", "@"))
        and all(unicodedata.category(char)[0] != "C" for char in value)
        and "\u2028" not in value
        and "\u2029" not in value
    )


def summarize(headers, rows, *, category_column, value_column) -> tuple[Group, ...]:
    """Use exact column names and literal group labels; never skip missing values."""
    if (
        type(headers) is not list
        or not 2 <= len(headers) <= 20
        or any(not _label(header) for header in headers)
        or len({header.casefold() for header in headers}) != len(headers)
        or not isinstance(category_column, str)
        or not isinstance(value_column, str)
        or category_column == value_column
        or category_column not in headers
        or value_column not in headers
        or type(rows) is not list
        or not 1 <= len(rows) <= 500
    ):
        raise ValueError("invalid analysis selection")
    category, numeric = headers.index(category_column), headers.index(value_column)
    groups = {}
    size = sum(map(len, headers))
    for row in rows:
        if type(row) is not list or len(row) != len(headers):
            raise ValueError("invalid analysis row")
        if any(
            not isinstance(cell, str)
            or len(cell) > 500
            or any(
                (ord(char) < 32 and char not in "\t\r\n")
                or 0xD800 <= ord(char) <= 0xDFFF
                or ord(char) in {0xFFFE, 0xFFFF}
                for char in cell
            )
            or cell.replace("\r\n", "\n").replace("\r", "\n").count("\n") > 10
            for cell in row
        ):
            raise ValueError("invalid analysis cell")
        size += sum(map(len, row))
        if size > 12000:
            raise ValueError("analysis source limit")
        label, value = row[category], row[numeric]
        if not _label(label) or len(label) > 40 or not NUMBER.fullmatch(value):
            raise ValueError("explicit nonempty group and canonical numeric value required")
        count, total = groups.get(label, (0, 0))
        groups[label] = (count + 1, total + int(Decimal(value) * 1000))
        if len(groups) > 12:
            raise ValueError("at most twelve groups")
    return tuple(Group(label, count, total) for label, (count, total) in groups.items())


def build(headers, rows, *, category_column, value_column, language):
    """Extend the reviewed CSV workbook; original records remain literal and complete."""
    if language not in ("ar", "en"):
        raise ValueError("unsupported analysis language")
    groups = summarize(headers, rows, category_column=category_column, value_column=value_column)
    original, _ = csv_review.build(headers, rows, trim=False, language=language)
    book = load_workbook(BytesIO(original))
    sheet = book.create_sheet("Analysis")
    ar = language == "ar"
    sheet.sheet_view.rightToLeft = ar
    sheet.sheet_view.showGridLines = False
    title = "تحليل البيانات" if ar else "Data analysis"
    note = (
        "مجاميع ثابتة من القيم المحددة؛ لا تتحدث تلقائيًا عند تعديل المصدر."
        if ar
        else "Static totals of selected values; source edits do not recalculate this analysis."
    )
    sheet.append([title])
    sheet.merge_cells("A1:C1")
    sheet["A1"].font = excel.HEADER_FONT
    sheet["A1"].fill = excel.HEADER_FILL
    sheet.append([note])
    sheet.merge_cells("A2:C2")
    sheet["A2"].alignment = Alignment(wrap_text=True, vertical="center")
    sheet.row_dimensions[2].height = 42
    sheet.append([category_column, "عدد السجلات" if ar else "Records", value_column])
    for cell in sheet[3]:
        cell.data_type = "s"
        cell.font, cell.fill = excel.HEADER_FONT, excel.HEADER_FILL
    for group in groups:
        sheet.append([group.label, group.count, Decimal(group.total_milli) / 1000])
        sheet.cell(sheet.max_row, 1).data_type = "s"
    end = sheet.max_row
    sheet.append(
        [
            "الإجمالي" if ar else "Total",
            sum(group.count for group in groups),
            Decimal(sum(group.total_milli for group in groups)) / 1000,
        ]
    )
    for row in sheet.iter_rows(min_row=3):
        for cell in row:
            cell.border = excel.BORDER
            cell.alignment = Alignment(wrap_text=True, vertical="center")
            if cell.row > 3:
                cell.font = excel.BODY_FONT
            if cell.column == 3 and cell.row > 3:
                cell.number_format = "#,##0.000"
        sheet.row_dimensions[row[0].row].height = 36
    sheet.column_dimensions["A"].width = 36
    sheet.column_dimensions["B"].width = 18
    sheet.column_dimensions["C"].width = 26
    sheet.freeze_panes = "A4"
    sheet.print_title_rows = "$1:$3"
    chart = BarChart()
    chart.type = "bar"
    chart.title = "المجموع حسب المجموعة" if ar else "Total by group"
    chart.add_data(Reference(sheet, min_col=3, min_row=3, max_row=end), titles_from_data=True)
    chart.series[0].cat = AxDataSource(
        strRef=StrRef(f=str(Reference(sheet, min_col=1, min_row=4, max_row=end)))
    )
    chart.x_axis.scaling.orientation = "maxMin"
    chart.series[0].graphicalProperties.solidFill = "176B55"
    chart.width = 22
    chart.height = max(10, 4 + 0.7 * len(groups))
    sheet.add_chart(chart, "E3")
    # Keep print scope explicit: the chart is an on-screen editable companion.
    sheet.print_area = f"A1:C{sheet.max_row}"
    excel.configure_print(sheet)
    content = BytesIO()
    book.save(content)
    book.close()
    return validate(content.getvalue(), "xlsx"), groups
