"""Estimated fit checks for editable synthetic presentation shapes."""

from io import BytesIO

import pytest
from pptx import Presentation
from pptx.util import Inches, Pt

from app.builders.pptx import build
from app.builders.schema import Deck
from app.evaluations.presentation_text_fit import inspect_text_fit


@pytest.fixture(autouse=True)
def database():
    yield


def deck_bytes():
    return build(
        Deck(
            slides=[
                {"title": "تقرير الأعمال", "bullets": ["مراجعة النتائج"]},
                {"title": "خطة العمل", "bullets": ["التنفيذ", "المتابعة"]},
                {"title": "Delivery", "bullets": ["Record 00123"]},
            ]
        )
    )


def mutate(data, name, change, *, slide=0):
    presentation = Presentation(BytesIO(data))
    shape = next(item for item in presentation.slides[slide].shapes if item.name == name)
    change(shape)
    output = BytesIO()
    presentation.save(output)
    return output.getvalue()


def test_native_arabic_and_english_frames_fit():
    report = inspect_text_fit(deck_bytes())
    assert report["passed"]
    assert report["checked_frames"] == 7
    assert report["excluded_shapes"] > 0
    assert report["human_review"] == "NOT_RUN"
    assert report["rendered_text_review"] == "NOT_RUN"


@pytest.mark.parametrize(
    ("name", "slide"),
    [("Slide title", 0), ("Slide content", 0), ("Content card 1", 1)],
)
def test_shortened_native_frames_report_overflow(name, slide):
    data = mutate(
        deck_bytes(), name, lambda shape: setattr(shape, "height", Inches(0.35)), slide=slide
    )
    report = inspect_text_fit(data)
    assert not report["passed"]
    assert any(
        issue["slide"] == slide + 1 and issue["code"] == "estimated_text_overflow"
        for issue in report["issues"]
    )


def test_excessive_margins_report_invalid_area():
    data = mutate(
        deck_bytes(),
        "Slide title",
        lambda shape: setattr(shape.text_frame, "margin_left", Inches(12)),
    )
    report = inspect_text_fit(data)
    assert report["issues"][0]["code"] == "invalid_text_area"


def test_unknown_font_is_not_claimed_as_fit():
    def change(shape):
        shape.text_frame.paragraphs[0].runs[0].font.name = "Other Font"

    report = inspect_text_fit(mutate(deck_bytes(), "Slide title", change))
    assert not report["passed"]
    assert report["issues"][0]["code"] == "unsupported_text_style"


def test_large_line_spacing_is_detected():
    def change(shape):
        shape.text_frame.paragraphs[0].line_spacing = Pt(200)

    report = inspect_text_fit(mutate(deck_bytes(), "Slide title", change))
    assert not report["passed"]
    assert report["issues"][0]["code"] == "estimated_text_overflow"


def test_narrowed_body_requires_more_lines():
    data = mutate(
        deck_bytes(), "Slide content", lambda shape: setattr(shape, "width", Inches(0.4))
    )
    report = inspect_text_fit(data)
    assert not report["passed"]
    assert any(issue["code"] == "estimated_text_overflow" for issue in report["issues"])
