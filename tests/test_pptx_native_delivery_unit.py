"""Builder-owned native delivery checks; no PostgreSQL, AI or Office subprocess."""

from io import BytesIO
from unittest.mock import AsyncMock

import pytest
from pptx import Presentation

from app.builders.pptx import build
from app.builders.pptx_content import inspect_pptx_content
from app.builders.schema import Deck
from app.evaluations.presentation_cases import CASES
from app.providers.documents import libreoffice
from app.providers.documents.base import DocumentError
from app.services.text_to_pptx.schema import source_plan_schema


@pytest.fixture(autouse=True)
def database():
    yield


@pytest.mark.parametrize("case", CASES, ids=lambda case: case.name)
def test_all_reference_decks_pass(case):
    deck = source_plan_schema(case.source, len(case.slides)).model_validate(case.reference()).deck
    assert inspect_pptx_content(deck, build(deck))


def reference():
    return Deck(
        slides=[
            {"title": "Review", "bullets": ["Not approved 00123", "Pending receipt"]},
            {
                "title": "سجل الطلبات",
                "table": {
                    "columns": ["المرجع", "المبلغ"],
                    "rows": [["00123", "125.50"], ["00017", "0"]],
                },
            },
            {
                "title": "الموعد التالي",
                "bullets": ["موعد \u200e2026-11-18\u200e", "أرسل\nالتقرير"],
            },
        ]
    )


def mutate(deck, change):
    pptx = Presentation(BytesIO(build(deck)))
    change(pptx)
    output = BytesIO()
    pptx.save(output)
    return output.getvalue()


def role(slide, name):
    return next(shape for shape in slide.shapes if shape.name == name)


def altered_title(pptx):
    role(pptx.slides[0], "Slide title").text = "Approved"


def swapped_table_values(pptx):
    table = role(pptx.slides[1], "Source records").table
    first, second = table.cell(1, 0), table.cell(2, 0)
    first.text, second.text = second.text, first.text


def wrong_footer(pptx):
    role(pptx.slides[0], "Slide number").text = "2 / 3"


def changed_source_marks(pptx):
    shape = next(
        shape
        for shape in pptx.slides[2].shapes
        if shape.has_text_frame and "2026-11-18" in shape.text
    )
    shape.text = shape.text.replace("\u200e", "")


@pytest.mark.parametrize(
    "change", [altered_title, swapped_table_values, wrong_footer, changed_source_marks]
)
def test_readback_rejects_changed_native_content(change):
    deck = reference()
    assert inspect_pptx_content(deck, build(deck))
    assert not inspect_pptx_content(deck, mutate(deck, change))


@pytest.mark.parametrize("corrupt", [False, True])
async def test_renderer_refuses_invalid_native_before_pdf(tmp_path, monkeypatch, corrupt):
    deck = reference()
    data = b"invalid pptx" if corrupt else mutate(deck, swapped_table_values)
    binary = tmp_path / "placeholder"
    binary.touch()
    renderer = libreoffice.LibreOfficeDocuments(binary=binary)
    convert = AsyncMock()
    monkeypatch.setattr(renderer, "_convert", convert)
    monkeypatch.setattr(libreoffice, "build_pptx", lambda deck: data)
    with pytest.raises(DocumentError, match="document_render_invalid"):
        await renderer.deck_pdf(deck)
    convert.assert_not_awaited()


@pytest.mark.parametrize("count", [1, 7, 30])
def test_slide_count_and_order(count):
    deck = Deck(
        slides=[
            {"title": "Report", "bullets": [f"Reference {10000 + index}"]} for index in range(count)
        ]
    )
    assert inspect_pptx_content(deck, build(deck))
    if count > 1:
        changed = mutate(
            deck,
            lambda pptx: setattr(role(pptx.slides[0], "Slide content"), "text", "Reference 10001"),
        )
        assert not inspect_pptx_content(deck, changed)


@pytest.mark.parametrize("count", [2, 3, 4, 5, 6])
def test_card_content_cannot_be_reordered(count):
    deck = Deck(
        slides=[
            {
                "title": "Topics",
                "bullets": ["First", "Second", "Third", "Fourth", "Fifth", "Sixth"][:count],
            }
        ]
    )
    assert inspect_pptx_content(deck, build(deck))

    def swap(pptx):
        first = role(pptx.slides[0], "Content card 1")
        second = role(pptx.slides[0], "Content card 2")
        first.text, second.text = second.text, first.text

    assert not inspect_pptx_content(deck, mutate(deck, swap))


async def test_renderer_passes_verified_native_to_pdf(tmp_path, monkeypatch):
    from reportlab.pdfgen import canvas

    deck = reference()
    binary = tmp_path / "placeholder"
    binary.touch()
    renderer = libreoffice.LibreOfficeDocuments(binary=binary)
    output = BytesIO()
    pdf = canvas.Canvas(output)
    for _slide in deck.slides:
        pdf.drawString(10, 10, "Synthetic page")
        pdf.showPage()
    pdf.save()

    async def convert(data, *, source_kind):
        assert source_kind == "pptx"
        assert inspect_pptx_content(deck, data)
        return output.getvalue()

    monkeypatch.setattr(renderer, "_convert", convert)
    result = await renderer.deck_pdf(deck)
    assert inspect_pptx_content(deck, result.pptx)
    assert result.pdf == output.getvalue()


@pytest.mark.parametrize(
    "change", ["hidden_slide", "hidden_shape", "off_slide", "zero_width", "rotation", "canvas"]
)
def test_readback_rejects_invisible_native_content(change):
    from pptx.oxml.ns import qn

    deck = reference()

    def modify(pptx):
        slide = pptx.slides[0]
        shape = role(slide, "Slide title")
        if change == "hidden_slide":
            slide._element.set("show", "0")
        elif change == "hidden_shape":
            next(shape._element.iter(qn("p:cNvPr"))).set("hidden", "1")
        elif change == "off_slide":
            shape.left = pptx.slide_width
        elif change == "zero_width":
            shape.width = 0
        elif change == "rotation":
            shape.rotation = 90
        else:
            pptx.slide_width *= 2

    assert not inspect_pptx_content(deck, mutate(deck, modify))
