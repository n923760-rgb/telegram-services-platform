"""Readback tests for literal Word content, independent of AI and PDF rendering."""

from io import BytesIO

import pytest
from docx import Document

from app.builders.word import build
from app.builders.word_schema import WordDesign, WordDocument
from app.evaluations.word_content_fidelity import inspect_word_content


@pytest.fixture(autouse=True)
def database():
    yield


def source():
    return WordDocument(
        title="سجل الطلبات",
        sections=[
            {
                "heading": "المراجعة",
                "paragraphs": ["المبلغ 125.50 SAR غير معتمد حتى 2026-12-05."],
                "bullets": ["رقم 00123 والبريد 00123@e.invalid"],
                "tables": [
                    {
                        "caption": "بيانات الطلب",
                        "columns": ["المرجع", "المبلغ"],
                        "rows": [["00123", "125.50"], ["00017", "28.75"]],
                    }
                ],
            },
            {"heading": "Delivery", "paragraphs": ["No approval before 2026-12-05."]},
        ],
    )


@pytest.mark.parametrize("professional", [False, True])
@pytest.mark.parametrize("include_title", [False, True])
def test_literal_native_word_roundtrip(professional, include_title):
    plan = source()
    data = build(plan, include_title=include_title, professional_template=professional)
    result = inspect_word_content(plan, data, include_title=include_title)
    assert result["passed"]
    assert result["semantic_review"] == "NOT_RUN"
    assert result["rendered_review"] == "NOT_RUN"


def test_known_date_formatting_marks():
    plan = source()
    data = build(plan, professional_template=True, format_dates=True)
    assert inspect_word_content(plan, data, format_dates=True)["passed"]


def changed(change):
    document = Document(BytesIO(build(source())))
    change(document)
    output = BytesIO()
    document.save(output)
    return inspect_word_content(source(), output.getvalue())


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("غير معتمد", "معتمد"),
        ("125.50", "125.05"),
        ("2026-12-05", "2026-05-12"),
    ],
)
def test_literal_changes_detected(old, new):
    def change(document):
        paragraph = next(p for p in document.paragraphs if old in p.text)
        paragraph.text = paragraph.text.replace(old, new)

    result = changed(change)
    assert not result["passed"]
    assert any(issue["code"] == "ordered_content" for issue in result["issues"])


def test_missing_paragraph_detected():
    def change(document):
        paragraph = document.paragraphs[1]
        paragraph._p.getparent().remove(paragraph._p)

    assert {"code": "block_count"} in changed(change)["issues"]


def test_swapped_table_values_detected():
    def change(document):
        table = document.tables[0]
        first, second = table.cell(1, 1), table.cell(2, 1)
        first.text, second.text = second.text, first.text

    result = changed(change)
    assert not result["passed"]
    assert any(issue["code"] == "table_content" for issue in result["issues"])


def test_leading_zero_identifier_detected():
    def change(document):
        document.tables[0].cell(1, 0).text = "123"

    result = changed(change)
    assert not result["passed"]
    assert any(issue["code"] == "table_content" for issue in result["issues"])


def test_unexpected_appended_content_detected():
    result = changed(lambda document: document.add_paragraph("Invented approval."))
    assert not result["passed"]
    assert {"code": "block_count"} in result["issues"]


@pytest.mark.parametrize("columns", [False, True])
def test_native_resume_readback(columns):
    from app.builders.word_content import inspect_word_content as inspect_native_content

    plan = source()
    plan.layout = "resume"
    plan.design = WordDesign(theme="modern")
    plan.resume_columns = columns
    plan.sections[1].page_break_before = columns
    plan = WordDocument.model_validate(plan.model_dump())
    assert inspect_native_content(plan, build(plan))["passed"]


def test_native_line_break_representation():
    plan = WordDocument(
        title="Order",
        sections=[
            {
                "paragraphs": ["First\rSecond\r\nThird"],
                "tables": [{"columns": ["Notes"], "rows": [["One\rTwo"]]}],
            }
        ],
    )
    assert inspect_word_content(plan, build(plan))["passed"]
