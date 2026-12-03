"""Read back native chart data and catch intentionally divergent caches/workbooks."""

from io import BytesIO

import pytest
from openpyxl import load_workbook
from pptx import Presentation

from app.builders.pptx_charts import build_chart_preview
from app.builders.schema import SlideTable
from app.evaluations.presentation_chart import inspect_chart_source


@pytest.fixture(autouse=True)
def database():
    yield


def source():
    return SlideTable(
        columns=["المعرف", "المبلغ"],
        rows=[["00123", "125.50"], ["00017", "28.75"]],
    )


def preview():
    return build_chart_preview(source(), category_column="المعرف", value_column="المبلغ")


def inspect(data):
    return inspect_chart_source(source(), data, category_column="المعرف", value_column="المبلغ")


def save(presentation):
    output = BytesIO()
    presentation.save(output)
    return output.getvalue()


def test_native_chart_keeps_source_and_editable_workbook():
    result = inspect(preview())
    assert result["passed"]
    assert result["expected_records"] == 2
    assert result["rendered_review"] == "NOT_RUN"


@pytest.mark.parametrize(
    ("xpath", "value", "issue"),
    [
        (".//c:cat//c:pt[@idx='0']/c:v", "123", "cached_categories"),
        (".//c:val//c:pt[@idx='0']/c:v", "999", "cached_values"),
        (".//c:val//c:f", "Sheet1!$A$2:$A$3", "chart_references"),
    ],
)
def test_cache_and_range_divergence(xpath, value, issue):
    presentation = Presentation(BytesIO(preview()))
    series = presentation.slides[0].shapes[0].chart.series[0]
    series._element.xpath(xpath)[0].text = value
    result = inspect(save(presentation))
    assert not result["passed"]
    assert issue in result["issues"]


@pytest.mark.parametrize(
    ("cell", "value", "issue"),
    [
        ("A2", 123, "workbook_categories"),
        ("B2", 999, "workbook_values"),
        ("B2", "=100+25.5", "workbook_values"),
        ("B1", "Other", "workbook_header"),
    ],
)
def test_workbook_divergence_even_with_correct_cache(cell, value, issue):
    presentation = Presentation(BytesIO(preview()))
    chart = presentation.slides[0].shapes[0].chart
    embedded = chart.part.chart_workbook
    workbook = load_workbook(BytesIO(embedded.xlsx_part.blob))
    workbook.active[cell] = value
    output = BytesIO()
    workbook.save(output)
    workbook.close()
    embedded.update_from_xlsx_blob(output.getvalue())
    result = inspect(save(presentation))
    assert not result["passed"]
    assert result["issues"] == [issue]
