"""Qualify the native chart cache and editable embedded source workbook."""

from io import BytesIO
from zipfile import ZipFile

import pytest
from openpyxl import load_workbook
from pptx import Presentation
from pptx.enum.chart import XL_CHART_TYPE

from app.builders.pptx_charts import build_chart_preview, source_records
from app.builders.schema import SlideTable
from app.design.themes import get_theme


@pytest.fixture(autouse=True)
def database():
    yield


def table(labels=("00123", "00017"), values=("125.50", "28.75")):
    return SlideTable(
        columns=["المعرف", "المبلغ بالريال"],
        rows=[list(row) for row in zip(labels, values, strict=True)],
    )


def records(data):
    return source_records(data, category_column="المعرف", value_column="المبلغ بالريال")


def preview(data):
    return build_chart_preview(
        data, category_column="المعرف", value_column="المبلغ بالريال", theme="executive"
    )


def test_native_chart_and_embedded_workbook_preserve_source_associations():
    raw = preview(table())
    prs = Presentation(BytesIO(raw))
    assert len(prs.slides) == 1
    chart = next(shape.chart for shape in prs.slides[0].shapes if shape.has_chart)
    assert chart.chart_type == XL_CHART_TYPE.BAR_CLUSTERED
    assert chart.series[0].name == "المبلغ بالريال"
    assert [item.label for item in chart.plots[0].categories] == ["00123", "00017"]
    assert tuple(chart.series[0].values) == (125.5, 28.75)
    assert chart.category_axis.reverse_order
    assert chart.value_axis.minimum_scale == 0
    assert chart.plots[0].data_labels.number_format == "0.00"
    assert str(chart.series[0].format.fill.fore_color.rgb) == get_theme("executive").accent
    with ZipFile(BytesIO(raw)) as archive:
        names = [
            name
            for name in archive.namelist()
            if name.startswith("ppt/embeddings/") and name.endswith(".xlsx")
        ]
        assert len(names) == 1
        workbook = load_workbook(BytesIO(archive.read(names[0])))
    try:
        sheet = workbook.active
        assert sheet["B1"].value == "المبلغ بالريال"
        assert sheet["A2"].value == "00123"
        assert sheet["A3"].value == "00017"
        assert sheet["B2"].value == 125.5
        assert sheet["B3"].value == 28.75
        assert sheet["B2"].number_format == sheet["B3"].number_format == "0.00"
        assert sheet["A2"].data_type == sheet["A3"].data_type == "s"
        assert all(
            cell.data_type != "f" and cell.hyperlink is None for row in sheet for cell in row
        )
    finally:
        workbook.close()


@pytest.mark.parametrize(
    "values",
    [
        ("00123", "00017"),
        ("-1", "2"),
        ("1e2", "2"),
        ("1,000", "2"),
        ("10 SAR", "20 SAR"),
        ("10%", "20%"),
        ("1.0", "2.00"),
        ("١٢", "٢٨"),
        ("1.0001", "2.0001"),
        ("1000000000", "2000000000"),
        ("0", "0"),
    ],
)
def test_chart_rejects_ambiguous_or_unsupported_values(values):
    with pytest.raises(ValueError):
        records(table(values=values))


@pytest.mark.parametrize(
    "label", ["=1+1", "+1", "-1", "@test", "https://example.invalid", "www.example.invalid", "A\nB"]
)
def test_chart_rejects_unsafe_spreadsheet_labels(label):
    with pytest.raises(ValueError):
        records(table(labels=(label, "Other")))


def test_duplicate_categories_and_unknown_columns_are_rejected():
    with pytest.raises(ValueError):
        records(table(labels=("Same", "Same")))
    with pytest.raises(ValueError):
        source_records(table(), category_column="Unknown", value_column="المبلغ بالريال")


def test_integer_values_keep_integer_format():
    assert records(table(values=("12", "28"))).number_format == "0"
