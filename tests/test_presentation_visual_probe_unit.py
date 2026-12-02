"""Visual diagnostics must catch known faults without claiming human review."""

from io import BytesIO

import pytest
from PIL import Image, ImageDraw
from pptx import Presentation
from pptx.util import Inches
from pypdf import PdfWriter

from app.builders.pptx import build
from app.evaluations.presentation_visual import (
    inspect_geometry,
    inspect_pdf_pages,
    raster_has_variation,
)
from app.ops.presentation_visual_probe import fixture, probe
from tests.word_pdf_fixtures import renderer


@pytest.fixture(autouse=True)
def database():
    yield


def image_bytes(color, *, mark=False):
    image = Image.new("RGB", (160, 90), color)
    if mark:
        ImageDraw.Draw(image).rectangle((10, 10, 70, 50), fill="#22558A")
    output = BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


def blank_pdf(count=1, *, width=960, height=540):
    writer = PdfWriter()
    for _ in range(count):
        writer.add_blank_page(width, height)
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


@pytest.mark.parametrize("theme", ["evergreen", "executive", "editorial"])
def test_geometry_accepts_native_cards_and_intentional_accents(theme):
    report = inspect_geometry(build(fixture(), theme=theme))
    assert report["passed"]
    assert report["slides"] == 4
    assert report["human_review"] == "NOT_RUN"


@pytest.mark.parametrize("fault", ["outside_slide", "content_overlap"])
def test_geometry_detects_known_faults(fault):
    presentation = Presentation(BytesIO(build(fixture())))
    title = next(shape for shape in presentation.slides[1].shapes if shape.name == "Slide title")
    if fault == "outside_slide":
        title.left = Inches(-1)
    else:
        card = next(
            shape for shape in presentation.slides[1].shapes if shape.name == "Content card 1"
        )
        title.top = card.top
    output = BytesIO()
    presentation.save(output)
    report = inspect_geometry(output.getvalue())
    assert not report["passed"]
    assert any(issue["code"] == fault and issue["slide"] == 2 for issue in report["issues"])


@pytest.mark.parametrize("color", ["#FFFFFF", "#22364A", "#F5F8FC"])
def test_uniform_background_is_not_content(color):
    assert not raster_has_variation(image_bytes(color))


def test_nonuniform_raster_has_variation():
    assert raster_has_variation(image_bytes("#FFFFFF", mark=True))


async def test_page_count_mismatch_reports_without_rasterizing():
    report = await inspect_pdf_pages(blank_pdf(), expected_pages=2)
    assert not report["passed"]
    assert report["issues"] == [{"code": "page_count"}]


async def test_blank_and_wrong_aspect_page_are_reported():
    report = await inspect_pdf_pages(blank_pdf(width=540, height=960), expected_pages=1)
    assert not report["passed"]
    assert {issue["code"] for issue in report["issues"]} == {
        "page_geometry",
        "near_uniform_raster",
    }


@pytest.mark.parametrize("count", [0, 7, True])
async def test_probe_page_budget_is_enforced(count):
    with pytest.raises(ValueError, match="diagnostic page limit"):
        await inspect_pdf_pages(blank_pdf(), expected_pages=count)


async def test_real_export_probe_uses_all_pages_and_reports_limits():
    report = await probe(renderer=renderer())
    assert report["passed"]
    assert report["default_pdf"]["pages"] == 4
    assert report["paired_native_source_preserved"]
    assert len(report["themes"]) == 3
    for review in (
        "human_review",
        "pdf_text_layer_review",
        "chart_pdf_review",
        "device_review",
        "provider_review",
    ):
        assert report[review] == "NOT_RUN"
