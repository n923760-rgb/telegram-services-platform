"""Native presentation renderer qualification; no provider or customer data."""

from io import BytesIO
from pathlib import Path

import pdfplumber
import pytest
from pptx import Presentation
from pypdf import PdfReader

from app.builders.schema import Deck
from app.providers.documents import libreoffice, render_runner
from app.providers.documents.base import DocumentError
from tests.word_pdf_fixtures import renderer


def example(count):
    return Deck(
        slides=[
            {"title": "Progress report", "bullets": [f"Reference {10000 + index}"]}
            for index in range(count)
        ]
    )


@pytest.mark.parametrize("count", [1, 7, 30])
async def test_native_export_retains_exact_count_and_slide_order(count):
    deck = example(count)
    snapshot = deck.model_dump_json()
    result = await renderer().deck_pdf(deck)
    pptx = Presentation(BytesIO(result.pptx))
    pdf = PdfReader(BytesIO(result.pdf), strict=True)
    assert len(pptx.slides) == len(pdf.pages) == count
    for index, (slide, page) in enumerate(zip(pptx.slides, pdf.pages, strict=True)):
        marker = f"Reference {10000 + index}"
        assert any(shape.has_text_frame and marker in shape.text for shape in slide.shapes)
        assert marker in page.extract_text()
        assert page.mediabox.width > page.mediabox.height > 0
    assert deck.model_dump_json() == snapshot


async def test_native_export_retains_editable_table_and_visual_arabic_date():
    deck = Deck(
        slides=[
            {"title": "متابعة الطلب", "bullets": ["موعد التسليم 2026-11-18"]},
            {
                "title": "Inventory",
                "table": {"columns": ["Reference", "Amount"], "rows": [["00123", "125.50"]]},
            },
        ]
    )
    result = await renderer().deck_pdf(deck)
    pptx = Presentation(BytesIO(result.pptx))
    table = next(shape.table for shape in pptx.slides[1].shapes if shape.has_table)
    assert table.cell(1, 0).text == "00123"
    assert table.cell(1, 1).text == "125.50"
    with pdfplumber.open(BytesIO(result.pdf)) as pdf:
        lines = {}
        for char in pdf.pages[0].chars:
            lines.setdefault(round(char["top"]), []).append(char)
        visual = [
            "".join(char["text"] for char in sorted(chars, key=lambda char: char["x0"]))
            for chars in lines.values()
        ]
        assert any("2026-11-18" in line for line in visual)
        assert not any("18-11-2026" in line for line in visual)
        assert "00123" in pdf.pages[1].extract_text()
        assert "125.50" in pdf.pages[1].extract_text()


async def test_presentation_renderer_rejects_uploaded_bytes():
    with pytest.raises(DocumentError, match="input_invalid"):
        await renderer().deck_pdf(b"uploaded PPTX")


async def test_presentation_renderer_rejects_wrong_page_count(monkeypatch):
    from tests.test_document_execution import pdf

    async def convert(self, content, *, source_kind):
        assert source_kind == "pptx"
        assert len(Presentation(BytesIO(content)).slides) == 2
        return pdf(1)

    monkeypatch.setattr(libreoffice.LibreOfficeDocuments, "_convert", convert)
    with pytest.raises(DocumentError, match="document_render_invalid"):
        await renderer().deck_pdf(example(2))


async def test_presentation_export_timeout_cleans_private_files(monkeypatch):
    directories = []

    async def export(module, args, **kwargs):
        source = Path(args[1])
        directories.append(source.parent)
        assert source.name == "source.pptx"
        assert Path(args[3], "user/registrymodifications.xcu").is_file()
        assert kwargs["timeout"] == 90
        raise DocumentError("document_render_timeout")

    monkeypatch.setattr(libreoffice, "run_child", export)
    with pytest.raises(DocumentError, match="document_render_timeout"):
        await renderer().deck_pdf(example(1))
    assert len(directories) == 1 and not directories[0].exists()


@pytest.mark.parametrize(
    "source,expected",
    [
        ("source.docx", "pdf:writer_pdf_Export"),
        ("source.pptx", "pdf:impress_pdf_Export"),
    ],
)
def test_launcher_selects_only_fixed_export_filters(monkeypatch, source, expected):
    calls = []
    monkeypatch.setattr(
        render_runner.sys,
        "argv",
        ["runner", "/usr/bin/libreoffice", "/tmp/" + source, "/tmp/output", "/tmp/profile"],
    )
    monkeypatch.setattr(render_runner.resource, "setrlimit", lambda *args: None)
    monkeypatch.setattr(render_runner.os, "execve", lambda *args: calls.append(args))
    render_runner.main()
    _, args, env = calls[0]
    assert args[args.index("--convert-to") + 1] == expected
    assert "BOT_TOKEN" not in env and "DATABASE_URL" not in env


def test_launcher_rejects_other_source_types_before_execution(monkeypatch):
    monkeypatch.setattr(
        render_runner.sys,
        "argv",
        ["runner", "/usr/bin/libreoffice", "/tmp/source.xls", "/tmp/output", "/tmp/profile"],
    )

    def unexpected(*args):
        pytest.fail("unexpected native execution")

    monkeypatch.setattr(render_runner.os, "execve", unexpected)
    monkeypatch.setattr(render_runner.resource, "setrlimit", unexpected)
    with pytest.raises(ValueError, match="unsupported native export source"):
        render_runner.main()
