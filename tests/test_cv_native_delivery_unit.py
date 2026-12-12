"""Verify the actual paired document renderer before the PDF subprocess."""

from io import BytesIO
from unittest.mock import AsyncMock

import pytest
from docx import Document

from app.builders.word import build
from app.providers.documents import libreoffice
from app.providers.documents.base import DocumentError
from app.services.cv_formatting.schema import Inputs, document, revision_schema
from tests.cv_fixtures import inputs, revision


@pytest.fixture(autouse=True)
def database():
    yield


def resume(language):
    source = inputs() | {"language": language}
    values = Inputs.parse(source)
    return document(values, revision_schema(values).model_validate(revision(source)))


@pytest.mark.parametrize("language", ["ar", "en", "bilingual", "bilingual_split"])
async def test_cv_pair_checks_native_content_before_conversion(tmp_path, monkeypatch, language):
    binary = tmp_path / "libreoffice"
    binary.touch()
    renderer = libreoffice.LibreOfficeDocuments(binary=binary)
    convert = AsyncMock(return_value=b"synthetic pdf")
    monkeypatch.setattr(renderer, "_convert", convert)
    result = await renderer.word_pdf(resume(language))
    assert result.pdf == b"synthetic pdf"
    assert result.docx.startswith(b"PK")
    convert.assert_awaited_once()


@pytest.mark.parametrize("damage", ["missing", "changed", "invalid"])
async def test_bad_native_cv_never_reaches_pdf_export(tmp_path, monkeypatch, damage):
    binary = tmp_path / "libreoffice"
    binary.touch()
    renderer = libreoffice.LibreOfficeDocuments(binary=binary)
    convert = AsyncMock()
    monkeypatch.setattr(renderer, "_convert", convert)

    def corrupt(*args, **kwargs):
        if damage == "invalid":
            return b"invalid"
        doc = Document(BytesIO(build(*args, **kwargs)))
        paragraph = next(p for p in doc.paragraphs if "00123" in p.text)
        if damage == "missing":
            paragraph._p.getparent().remove(paragraph._p)
        else:
            paragraph.text = paragraph.text.replace("00123", "123")
        output = BytesIO()
        doc.save(output)
        return output.getvalue()

    monkeypatch.setattr(libreoffice, "build", corrupt)
    with pytest.raises(DocumentError, match="document_render_invalid"):
        await renderer.word_pdf(resume("ar"))
    convert.assert_not_awaited()


async def test_shared_renderer_preserves_explicit_marks_and_hidden_title(tmp_path, monkeypatch):
    from app.builders.word_schema import WordDocument

    binary = tmp_path / "libreoffice"
    binary.touch()
    renderer = libreoffice.LibreOfficeDocuments(binary=binary)
    monkeypatch.setattr(renderer, "_convert", AsyncMock(return_value=b"synthetic pdf"))
    plan = WordDocument(
        title="Hidden",
        sections=[{"paragraphs": ["مرجع \u200e00123", "", "Next"]}],
    )
    result = await renderer.word_pdf(plan, include_title=False)
    assert [p.text for p in Document(BytesIO(result.docx)).paragraphs] == [
        "مرجع \u200e00123",
        "",
        "Next",
    ]
