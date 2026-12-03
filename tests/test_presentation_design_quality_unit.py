"""Native design readback on healthy and deliberately modified synthetic decks."""

from io import BytesIO

import pytest
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Pt

from app.builders.pptx import build
from app.design.themes import get_theme
from app.evaluations.presentation_design_quality import inspect_design
from app.ops.presentation_visual_probe import fixture


@pytest.fixture(autouse=True)
def database():
    yield


def mutate(name, change, *, slide=0):
    presentation = Presentation(BytesIO(build(fixture())))
    shape = next(item for item in presentation.slides[slide].shapes if item.name == name)
    change(shape)
    output = BytesIO()
    presentation.save(output)
    return output.getvalue()


@pytest.mark.parametrize("theme", ["evergreen", "executive", "editorial"])
def test_native_themes_preserve_palette_and_contrast(theme):
    report = inspect_design(build(fixture(), theme=theme), theme=theme)
    assert report["passed"]
    assert report["checked_shapes"] > 0
    assert report["human_review"] == "NOT_RUN"
    assert report["rendered_review"] == "NOT_RUN"


def test_wrong_palette_is_detected():
    report = inspect_design(build(fixture()), theme="editorial")
    assert not report["passed"]
    assert any(issue["code"] == "unexpected_slide_background" for issue in report["issues"])


def test_low_contrast_text_is_detected():
    def change(shape):
        run = shape.text_frame.paragraphs[0].runs[0]
        run.font.color.rgb = RGBColor.from_string(get_theme("evergreen").cover)

    report = inspect_design(mutate("Slide title", change), theme="evergreen")
    assert not report["passed"]
    assert any(issue["code"] == "low_text_contrast" for issue in report["issues"])


def test_unexpected_font_is_detected():
    def change(shape):
        shape.text_frame.paragraphs[0].runs[0].font.name = "Other Font"

    report = inspect_design(mutate("Slide title", change), theme="evergreen")
    assert not report["passed"]
    assert report["issues"][0]["code"] == "unexpected_font"


def test_tiny_text_is_detected():
    def change(shape):
        shape.text_frame.paragraphs[0].runs[0].font.size = Pt(5)

    report = inspect_design(mutate("Slide title", change), theme="evergreen")
    assert not report["passed"]
    assert report["issues"][0]["code"] == "unexpected_font_size"


def test_table_header_fill_is_detected():
    def change(shape):
        shape.table.cell(0, 0).fill.fore_color.rgb = RGBColor(255, 255, 255)

    report = inspect_design(mutate("Source records", change, slide=2), theme="evergreen")
    assert not report["passed"]
    codes = {issue["code"] for issue in report["issues"]}
    assert {"unexpected_table_fill", "low_text_contrast"} <= codes


def test_wrong_card_accent_is_detected():
    def change(shape):
        shape.fill.fore_color.rgb = RGBColor(0, 0, 0)

    report = inspect_design(mutate("Card accent 1", change, slide=1), theme="evergreen")
    assert not report["passed"]
    assert report["issues"][0]["code"] == "unexpected_accent"
