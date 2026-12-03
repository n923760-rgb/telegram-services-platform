"""Real synthetic PDF pages for the shared visual diagnostic."""

from io import BytesIO

import pytest
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from app.evaluations.document_visual import inspect_document_pages
from app.ops.document_visual_probe import probe
from tests.word_pdf_fixtures import renderer


@pytest.fixture(autouse=True)
def database():
    yield


def fixture_pdf(*pages, size=A4):
    output = BytesIO()
    document = canvas.Canvas(output, pagesize=size)
    for index, body in enumerate(pages, 1):
        if body:
            document.drawString(48, size[1] - 72, "Synthetic report 00123")
        document.drawCentredString(size[0] / 2, 24, str(index))
        document.showPage()
    document.save()
    return output.getvalue()


async def test_a4_body_and_footer_pass():
    result = await inspect_document_pages(
        fixture_pdf(True, True),
        expected_pages=2,
        expected_ratio=A4[0] / A4[1],
        exclude_footer=True,
    )
    assert result["passed"]
    assert result["pages"] == 2
    assert result["human_review"] == "NOT_RUN"


async def test_footer_only_page_detected_in_known_report_template():
    result = await inspect_document_pages(
        fixture_pdf(True, False, True),
        expected_pages=3,
        expected_ratio=A4[0] / A4[1],
        exclude_footer=True,
    )
    assert not result["passed"]
    assert result["issues"] == [{"page": 2, "code": "near_uniform_body"}]


async def test_footer_exclusion_is_not_applied_to_other_templates():
    result = await inspect_document_pages(fixture_pdf(False), expected_pages=1)
    assert result["passed"]


async def test_wrong_document_ratio_reports_geometry():
    result = await inspect_document_pages(
        fixture_pdf(True, size=(960, 540)), expected_pages=1, expected_ratio=A4[0] / A4[1]
    )
    assert result["issues"] == [{"page": 1, "code": "page_geometry"}]
    assert not result["passed"]


@pytest.mark.parametrize("ratio", [0, -1, True, float("nan"), float("inf")])
async def test_invalid_document_ratio_is_rejected(ratio):
    with pytest.raises(ValueError, match="diagnostic page ratio"):
        await inspect_document_pages(fixture_pdf(True), expected_pages=1, expected_ratio=ratio)


async def test_real_builder_exports_use_shared_visual_diagnostics():
    result = await probe(renderer=renderer())
    assert result["passed"]
    assert set(result["documents"]) == {"native_pdf", "word_pdf"}
    assert all(item["pages"] == 1 for item in result["documents"].values())
    for review in ("human_review", "text_layer_review", "table_review", "device_review"):
        assert result[review] == "NOT_RUN"
