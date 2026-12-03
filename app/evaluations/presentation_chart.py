"""Readback checks for the builder-owned single-series chart preview.

Compare cached chart values and the editable embedded workbook against the
same explicit source selection. Not a general uploaded-PPTX validator.
"""

from decimal import Decimal
from io import BytesIO

from openpyxl import load_workbook
from pptx import Presentation
from pptx.enum.chart import XL_CHART_TYPE

from app.builders.pptx_charts import source_records
from app.builders.quality import validate
from app.builders.schema import SlideTable


def inspect_chart_source(
    table: SlideTable, data: bytes, *, category_column: str, value_column: str
) -> dict:
    records = source_records(table, category_column=category_column, value_column=value_column)
    issues = []
    presentation = Presentation(BytesIO(validate(data, "pptx")))
    if len(presentation.slides) != 1 or len(presentation.slides[0].shapes) != 1:
        issues.append("chart_shape_count")
    else:
        shape = presentation.slides[0].shapes[0]
        if not shape.has_chart:
            issues.append("missing_native_chart")
        else:
            _inspect_chart(shape.chart, records, issues)
    return {
        "passed": not issues,
        "expected_records": len(records.categories),
        "issues": issues,
        "rendered_review": "NOT_RUN",
    }


def _inspect_chart(chart, records, issues):
    if (
        chart.chart_type != XL_CHART_TYPE.BAR_CLUSTERED
        or len(chart.plots) != 1
        or len(chart.series) != 1
    ):
        issues.append("chart_structure")
        return
    series = chart.series[0]
    if series.name != records.series:
        issues.append("series_name")
    if tuple(category.label for category in chart.plots[0].categories) != records.categories:
        issues.append("cached_categories")
    if len(series.values) != len(records.values) or any(
        value is None or Decimal(str(value)) != expected
        for value, expected in zip(series.values, records.values, strict=True)
    ):
        issues.append("cached_values")
    end = len(records.categories) + 1
    expected_refs = ["Sheet1!$B$1", f"Sheet1!$A$2:$A${end}", f"Sheet1!$B$2:$B${end}"]
    if series._element.xpath(".//c:f/text()") != expected_refs:
        issues.append("chart_references")
    workbook_part = chart.part.chart_workbook.xlsx_part
    if workbook_part is None:
        issues.append("missing_editable_workbook")
        return
    workbook = load_workbook(BytesIO(validate(workbook_part.blob, "xlsx")), data_only=False)
    try:
        if workbook.sheetnames != ["Sheet1"]:
            issues.append("workbook_sheet")
            return
        sheet = workbook["Sheet1"]
        if sheet.max_row != end or sheet.max_column != 2:
            issues.append("workbook_dimensions")
            return
        if sheet["A1"].value is not None or sheet["B1"].value != records.series:
            issues.append("workbook_header")
        elif sheet["B1"].data_type != "s":
            issues.append("workbook_header")
        for row, category in enumerate(records.categories, 2):
            label = sheet.cell(row, 1)
            if label.data_type != "s" or label.value != category:
                issues.append("workbook_categories")
                break
        for row, value in enumerate(records.values, 2):
            number = sheet.cell(row, 2)
            if (
                number.data_type != "n"
                or type(number.value) not in (int, float)
                or Decimal(str(number.value)) != value
                or number.number_format != records.number_format
            ):
                issues.append("workbook_values")
                break
    finally:
        workbook.close()
