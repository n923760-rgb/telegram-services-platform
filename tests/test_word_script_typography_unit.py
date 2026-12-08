"""Arabic and Latin font hierarchy must agree after all Word styling passes."""

from io import BytesIO

import pytest
from docx import Document
from docx.oxml.ns import qn

from app.builders.word import build
from app.builders.word_content import inspect_word_content
from app.builders.word_schema import WordDocument


@pytest.fixture(autouse=True)
def database():
    yield


def check_properties(properties):
    if properties is None:
        return
    for plain, complex_script in (("b", "bCs"), ("i", "iCs"), ("sz", "szCs")):
        source = properties.find(qn("w:" + plain))
        if source is not None:
            target = properties.find(qn("w:" + complex_script))
            assert target is not None
            assert dict(source.attrib) == dict(target.attrib)


def effective_size(paragraph, run, name):
    property_name = qn("w:" + name)
    direct = run._r.rPr.find(property_name)
    if direct is not None:
        return int(direct.get(qn("w:val")))
    style = paragraph.style
    while style is not None:
        properties = style.element.rPr
        item = properties.find(property_name) if properties is not None else None
        if item is not None:
            return int(item.get(qn("w:val")))
        style = style.base_style
    pytest.fail("missing explicit or inherited size")


@pytest.mark.parametrize("template", [False, True])
@pytest.mark.parametrize("theme", [None, "modern", "classic", "editorial"])
def test_bilingual_word_hierarchy_uses_equal_sizes_and_weights(template, theme):
    plan = WordDocument(
        title="تقرير الأداء 2026-12-05",
        sections=[
            {
                "subtitle": "العنوان الفرعي",
                "heading": "الملخص التنفيذي",
                "paragraphs": ["المبلغ 125.50، راجع 00123@example.invalid"],
                "bullets": ["نتيجة المراجعة"],
                "blocks": [{"kind": "lead", "text": "تفاصيل الأداء"}],
                "tables": [
                    {
                        "caption": "جدول",
                        "columns": ["المرجع", "Amount"],
                        "rows": [["00123", "125.50"]],
                    }
                ],
            }
        ],
        design={"theme": theme} if theme else None,
    )
    data = build(plan, professional_template=template, format_dates=True)
    assert inspect_word_content(plan, data, format_dates=True)["passed"]
    doc = Document(BytesIO(data))
    for name in ("Normal", "Title", "Subtitle", "Heading 1", "Heading 2", "List Bullet"):
        check_properties(doc.styles[name].element.rPr)
    for properties in doc.element.body.iter(qn("w:rPr")):
        check_properties(properties)
    title, subtitle, heading, body = doc.paragraphs[:4]
    for paragraph in (title, subtitle, heading, body):
        for run in paragraph.runs:
            assert effective_size(paragraph, run, "sz") == effective_size(paragraph, run, "szCs")
    assert effective_size(title, title.runs[0], "sz") == (44 if theme is None else 48)
    assert effective_size(body, body.runs[0], "sz") == 22
    assert (
        effective_size(heading, heading.runs[0], "sz")
        == {None: 28, "modern": 24, "classic": 24, "editorial": 22}[theme]
    )
    contact = next(run for run in body.runs if "00123@example.invalid" in run.text)
    assert contact._r.rPr.find(qn("w:rtl")).get(qn("w:val")) == "0"


@pytest.mark.parametrize("template", [False, True])
def test_compact_resume_final_run_overrides_keep_script_parity(template):
    plan = WordDocument(
        title="السيرة الذاتية",
        layout="resume",
        design={"theme": "modern", "density": "compact"},
        sections=[
            {
                "title": "محمد",
                "subtitle": "مدير المشروع",
                "paragraphs": ["البريد 00123@example.invalid"],
                "heading": "الخبرة",
            }
        ],
    )
    data = build(plan, professional_template=template)
    assert inspect_word_content(plan, data)["passed"]
    doc = Document(BytesIO(data))
    for properties in doc.element.body.iter(qn("w:rPr")):
        check_properties(properties)
    for paragraph in doc.paragraphs:
        for run in paragraph.runs:
            assert effective_size(paragraph, run, "sz") == effective_size(paragraph, run, "szCs")
