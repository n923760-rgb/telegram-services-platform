"""Professional tables retain native source data and reviewed typography."""

from datetime import datetime
from io import BytesIO

import pytest
from docx import Document
from docx.oxml.ns import qn
from docx.shared import Pt
from openpyxl import load_workbook

from app.builders import excel, word
from app.builders.schema import Table
from app.builders.word_schema import WordDocument
from app.design.themes import get_theme


@pytest.fixture(autouse=True)
def database():
    yield


@pytest.mark.parametrize("template", [False, True])
@pytest.mark.parametrize(
    ("theme", "palette"),
    [("modern", "evergreen"), ("classic", "executive"), ("editorial", "editorial")],
)
def test_word_theme_preserves_editable_table_and_arabic_header(template, theme, palette):
    columns = ["المعرف", "المبلغ"]
    rows = [["00123", "125.50"], ["00017", "28.75"]]
    source = WordDocument(
        title="تقرير الطلبات",
        design={"theme": theme},
        sections=[{"heading": "الطلبات", "tables": [{"columns": columns, "rows": rows}]}],
    )
    snapshot = source.model_dump()
    native = Document(BytesIO(word.build(source, professional_template=template)))
    table = native.tables[0]
    colors = get_theme(palette)
    assert [[cell.text for cell in row.cells] for row in table.rows] == [columns, *rows]
    for index, row in enumerate(table.rows):
        background = (
            colors.accent if index == 0 else colors.table_stripe if index == 1 else "FFFFFF"
        )
        for cell in row.cells:
            shading = cell._tc.tcPr.find(qn("w:shd"))
            assert shading.get(qn("w:fill")) == background
            for run in cell.paragraphs[0].runs:
                assert run.font.size == Pt(10)
                assert str(run.font.color.rgb) == (colors.cover_text if index == 0 else colors.dark)
                assert run._r.rPr.find(qn("w:szCs")).get(qn("w:val")) == "20"
                assert run._r.rPr.find(qn("w:bCs")).get(qn("w:val")) == ("1" if index == 0 else "0")
    assert table.rows[0]._tr.trPr.find(qn("w:tblHeader")) is not None
    assert source.model_dump() == snapshot


def test_word_default_table_keeps_existing_neutral_colors():
    source = WordDocument(
        title="Report",
        sections=[{"heading": "Records", "tables": [{"columns": ["ID"], "rows": [["00123"]]}]}],
    )
    doc = Document(BytesIO(word.build(source)))
    assert doc.tables[0].cell(0, 0)._tc.tcPr.find(qn("w:shd")).get(qn("w:fill")) == "E9EEF2"
    assert doc.tables[0].cell(1, 0).text == "00123"


def test_excel_width_accounts_for_visible_grouping_and_percent_without_changing_values():
    source = Table(
        title="Records",
        columns=["ID", "Amount", "Ratio", "Date"],
        rows=[["00123", 123456789012345, 1234567890123.45, "2026-10-08"]],
        column_formats=[
            {"kind": "text"},
            {"kind": "number"},
            {"kind": "percent"},
            {"kind": "date"},
        ],
    )
    sheet = load_workbook(BytesIO(excel.build(source))).active
    assert sheet["A4"].value == "00123"
    assert sheet["B4"].value == 123456789012345
    assert sheet["C4"].value == 1234567890123.45
    assert sheet["D4"].value == datetime(2026, 10, 8)
    for letter, text in (("B", "123,456,789,012,345"), ("C", "123456789012345%")):
        assert sheet.column_dimensions[letter].width >= excel._display_width(text) + 2 - 1e-9
    assert sheet["B4"].number_format == "#,##0"
    assert sheet["C4"].number_format.endswith("%")
    assert sheet.tables["Records"].ref == "A3:D4"


@pytest.mark.parametrize(
    ("value", "kind", "expected"),
    [(0.125, "percent", "12.5%"), (-1250.5, "number", "-1,250.5"), (0, "number", "0")],
)
def test_excel_measurement_matches_supported_display_format(value, kind, expected):
    source = Table(
        title="Records", columns=["Value"], rows=[[value]], column_formats=[{"kind": kind}]
    )
    sheet = load_workbook(BytesIO(excel.build(source))).active
    assert excel._display_text(sheet["A4"]) == expected
    assert sheet["A4"].value == value
