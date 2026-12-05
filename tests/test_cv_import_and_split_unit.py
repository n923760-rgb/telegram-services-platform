import json
from io import BytesIO
from types import SimpleNamespace

import pdfplumber
import pytest
from docx import Document
from docx.oxml.ns import qn
from PIL import Image
from pydantic import ValidationError
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

from app.builders.word import build
from app.providers.documents.rendering import WordFiles
from app.providers.storage import LocalStorage, OwnedStorage
from app.services.base import ServiceError
from app.services.cv_formatting.import_cv import EditRequest, import_cv, pdf_lines, source_lines
from app.services.cv_formatting.service import CvFormatting
from tests.cv_fixtures import inputs, planned
from tests.word_pdf_fixtures import renderer


@pytest.fixture(autouse=True)
def database():
    yield


def cv_pdf(lines, *, portrait=False, replacement=None):
    output = BytesIO()
    canvas = Canvas(output)
    if portrait:
        canvas.drawImage(ImageReader(Image.new("RGB", (8, 8))), 500, 730)
    for index, line in enumerate(lines):
        if index == 1 and replacement:
            canvas.beginForm("career")
            value = replacement.encode("utf-16-be").hex()
            canvas.addLiteral(f"/Span << /ActualText <FEFF{value}> >> BDC")
        canvas.drawString(60, 780 - 18 * index, line)
        if index == 1 and replacement:
            canvas.addLiteral("EMC")
            canvas.endForm()
            canvas.doForm("career")
    canvas.showPage()
    canvas.save()
    return output.getvalue()


@pytest.mark.parametrize("mode", ["edit_text", "edit_pdf"])
async def test_import_uses_owned_source_and_delivers_editable_cv(mode, tmp_path):
    storage = OwnedStorage(LocalStorage(tmp_path), 1)
    lines = ["Sam Example", "Skills", "Excel", "Contact: sample@example.invalid"]
    request = {"language": "en", "mode": mode}
    if mode == "edit_text":
        request["source_text"] = "\n".join(lines)
    else:
        request["source_pdf"] = storage.save("input.pdf", cv_pdf(lines), "application/pdf").key
    calls = []

    async def extract(schema, source, _prompt):
        calls.append(json.loads(source))
        if len(calls) == 1:
            assert calls[-1] == [lines[0], *lines[2:]]
            return schema.model_validate({"fields": ["full_name", "skills", "contact"]})
        segments = calls[-1]["segments"]
        assert {item["text"] for item in segments.values()} == set(lines[2:])
        return schema.model_validate(
            {
                "design": {"theme": "classic"},
                "section_order": ["summary", "skills"],
                "bodies": [
                    {
                        "language": "en",
                        "full_name": lines[0],
                        "summary": {
                            "text": "Knowledge of spreadsheets.",
                            "source_ids": ["skills:1"],
                        },
                        "segments": [
                            {"id": key, "text": item["text"], "presentation": "paragraph"}
                            for key, item in segments.items()
                        ],
                    }
                ],
            }
        )

    async def render(doc, *, include_title):
        return WordFiles(
            docx=build(doc, professional_template=True, include_title=include_title),
            pdf=cv_pdf(["PDF preview"]),
        )

    service = CvFormatting()
    service.runtime = SimpleNamespace(
        ai=SimpleNamespace(extract=extract),
        renderer=SimpleNamespace(word_pdf=render),
        storage=storage,
    )
    service.input_schema.validate_inputs(request)
    assert service.needs_ai(request)
    result = await service.run(request)
    assert [item.filename for item in result.artifacts] == ["cv.docx", "cv.pdf"]
    doc = Document(BytesIO(storage.read(result.artifacts[0].key)))
    assert [p.text for p in doc.paragraphs] == [
        lines[0],
        lines[-1],
        "Professional summary",
        "Knowledge of spreadsheets.",
        "Skills",
        "Excel",
    ]
    assert not doc.tables


async def test_unreadable_upload_is_rejected_before_provider(tmp_path):
    storage = OwnedStorage(LocalStorage(tmp_path), 1)
    file = storage.save("input.pdf", cv_pdf([]), "application/pdf")

    async def unexpected(*args):
        pytest.fail("unreadable input must not reach AI")

    service = CvFormatting()
    service.runtime = SimpleNamespace(ai=SimpleNamespace(extract=unexpected), storage=storage)
    with pytest.raises(ServiceError, match="cv_source_unreadable"):
        await service.run({"language": "en", "mode": "edit_pdf", "source_pdf": file.key})


async def test_lossy_arabic_cv_is_rejected_even_after_portrait_before_provider(tmp_path):
    storage = OwnedStorage(LocalStorage(tmp_path), 1)
    source = cv_pdf(["Sam Example", "Career fallback 00123"], portrait=True, replacement="يُراجع")
    file = storage.save("input.pdf", source, "application/pdf")

    async def unexpected(*args):
        pytest.fail("loss-prone text must not reach AI")

    service = CvFormatting()
    service.runtime = SimpleNamespace(ai=SimpleNamespace(extract=unexpected), storage=storage)
    with pytest.raises(ServiceError, match="cv_source_unreadable"):
        await service.run({"language": "ar", "mode": "edit_pdf", "source_pdf": file.key})


def test_cv_with_selectable_text_and_portrait_remains_readable():
    lines = ["Sam Example", "Spreadsheet records 00123"]
    assert pdf_lines(cv_pdf(lines, portrait=True, replacement=lines[1])) == lines


def test_cv_import_ignores_heading_punctuation_but_keeps_inline_content():
    lines = ["سامي المثال", "المهارات ：", "Excel", "Education :", "Education: Diploma"]
    assert source_lines("\n".join(lines)) == [lines[0], lines[2], lines[4]]
    assert pdf_lines(cv_pdf(["Sam Example", "Skills :", "Excel"])) == ["Sam Example", "Excel"]


@pytest.mark.parametrize(
    "invalid_name", ["١", "sam@example.invalid", "Mobile 0500123456", "https://example.invalid"]
)
async def test_cv_import_rejects_page_numbers_and_contacts_as_names(invalid_name):
    request = EditRequest.parse(
        {
            "language": "ar",
            "mode": "edit_text",
            "source_text": f"{invalid_name}\nسامي المثال\nExcel",
        }
    )

    async def extract(schema, _source, _prompt):
        wrong = {"fields": ["full_name", "additional", "skills"]}
        with pytest.raises(ValidationError) as error:
            schema.model_validate(wrong)
        assert error.value.errors()[0]["type"] == "cv_import_name"
        corrected = schema.model_validate({"fields": ["additional", "full_name", "skills"]})
        assert corrected.as_inputs().full_name == "سامي المثال"
        return SimpleNamespace(model_dump=lambda: wrong)

    with pytest.raises(ServiceError, match="provider_invalid"):
        await import_cv(SimpleNamespace(ai=SimpleNamespace(extract=extract)), request)


@pytest.mark.parametrize("mode", ["edit_text", "edit_pdf"])
@pytest.mark.parametrize("entries", [["Career note"] * 23, ["x" * 100] * 22])
async def test_impossible_split_fails_before_classification(mode, entries, tmp_path):
    storage = OwnedStorage(LocalStorage(tmp_path), 1)
    lines = ["Sam Example", *entries]
    request = {"language": "bilingual_split", "mode": mode}
    if mode == "edit_text":
        request["source_text"] = "\n".join(lines)
        with pytest.raises(ServiceError, match="cv_split_source_too_long"):
            CvFormatting.needs_ai(request)
        assert CvFormatting.needs_ai(request | {"language": "bilingual"})
    else:
        artifact = storage.save("input.pdf", cv_pdf(lines), "application/pdf")
        request["source_pdf"] = artifact.key

    async def unexpected(*args):
        pytest.fail("oversized split input must not reach AI")

    service = CvFormatting()
    service.runtime = SimpleNamespace(ai=SimpleNamespace(extract=unexpected), storage=storage)
    with pytest.raises(ServiceError, match="cv_split_source_too_long"):
        await service.run(request)


def test_split_text_allows_exact_limits_excluding_the_name():
    # Twenty-two content lines totaling exactly 2000 characters.
    lines = ["Sam Example", *(["a" * 90] * 21), "b" * 110]
    assert CvFormatting.needs_ai(
        {"language": "bilingual_split", "mode": "edit_text", "source_text": "\n".join(lines)}
    )


async def test_split_cv_uses_editable_columns_and_one_rendered_page():
    source = inputs("ar") | {"language": "bilingual_split"}
    doc = planned(source)
    result = await renderer().word_pdf(doc)
    word = Document(BytesIO(result.docx))
    assert not word.tables
    assert word.sections[0]._sectPr.find(qn("w:cols")).get(qn("w:num")) == "2"
    with pdfplumber.open(BytesIO(result.pdf)) as pdf:
        assert len(pdf.pages) == 1
        page = pdf.pages[0]
        halves = [
            page.crop((0, 0, page.width / 2, page.height)),
            page.crop((page.width / 2, 0, page.width, page.height)),
        ]
        left, right = [half.extract_text() for half in halves]
        assert "Sam Example" in left and "Sam Example" not in right
        assert all("sample@example.invalid" in text for text in (left, right))
        assert "00017" in left and "00017" in right
        # The matching section rules must share a baseline despite different text lengths.
        midpoint = page.width / 2
        rules = [line for line in page.lines if line["width"] > 50 and line["height"] < 0.1]
        left_rules = {round(line["top"], 1) for line in rules if line["x1"] < midpoint}
        right_rules = {round(line["top"], 1) for line in rules if line["x0"] > midpoint}
        assert len(left_rules) >= 3
        assert left_rules == right_rules
