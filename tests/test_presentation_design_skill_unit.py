"""Ensure design orchestration retains the deck and bounds explicit chart requests."""

from io import BytesIO
from unittest.mock import patch

import pytest
from pptx import Presentation

from app.builders.schema import Deck
from app.design.themes import get_theme
from app.evaluations.presentation import inspect_native
from app.skills.presentation_design import ChartIntent
from app.skills.registry import PRESENTATION_DESIGN, SKILLS


@pytest.fixture(autouse=True)
def database():
    yield


def deck():
    return Deck.model_validate(
        {
            "slides": [
                {"title": "تقرير العمل", "bullets": ["مراجعة النتائج"]},
                {"title": "الإجراءات", "bullets": ["المراجعة", "المتابعة"]},
                {
                    "title": "الطلبات",
                    "table": {
                        "columns": ["المعرف", "المبلغ", "الحالة"],
                        "rows": [["00123", "125.50", "معلق"], ["00017", "28.75", "مكتمل"]],
                    },
                },
            ]
        }
    )


def test_registry_exposes_bounded_native_operations():
    assert SKILLS["presentation.design"] is PRESENTATION_DESIGN
    assert PRESENTATION_DESIGN.operations == ("pptx.build", "pptx.chart_preview")


@pytest.mark.parametrize(
    ("purpose", "theme"),
    [("general", "evergreen"), ("business", "executive"), ("editorial", "editorial")],
)
def test_design_purpose_and_layout_preserve_all_source_content(purpose, theme):
    original = deck()
    snapshot = original.model_dump()
    result = PRESENTATION_DESIGN.run(original, purpose=purpose)
    assert result.theme == theme
    assert result.layouts == ("cover", "duo", "table")
    assert result.chart_preview is None
    assert inspect_native(original, result.presentation)
    prs = Presentation(BytesIO(result.presentation))
    assert str(prs.slides[0].background.fill.fore_color.rgb) == get_theme(theme).cover
    assert original.model_dump() == snapshot


def test_explicit_chart_is_separate_and_never_replaces_source_table():
    original = deck()
    result = PRESENTATION_DESIGN.run(
        original, purpose="business", chart=ChartIntent(2, "المعرف", "المبلغ")
    )
    assert inspect_native(original, result.presentation)
    assert result.chart_preview is not None
    preview = Presentation(BytesIO(result.chart_preview))
    assert len(preview.slides) == 1
    chart = next(shape.chart for shape in preview.slides[0].shapes if shape.has_chart)
    assert tuple(chart.series[0].values) == (125.5, 28.75)
    assert [item.label for item in chart.plots[0].categories] == ["00123", "00017"]
    assert str(chart.series[0].format.fill.fore_color.rgb) == get_theme("executive").accent


@pytest.mark.parametrize(
    "intent",
    [
        ChartIntent(-1, "المعرف", "المبلغ"),
        ChartIntent(3, "المعرف", "المبلغ"),
        ChartIntent(True, "المعرف", "المبلغ"),
        ChartIntent(0, "المعرف", "المبلغ"),
        ChartIntent(2, "المعرف", "الحالة"),
        ChartIntent(2, "المعرف", "المعرف"),
        ChartIntent(2, "غير موجود", "المبلغ"),
    ],
)
def test_invalid_chart_request_is_rejected_before_rendering(intent):
    with (
        patch("app.skills.presentation_design.build") as build,
        pytest.raises(ValueError),
    ):
        PRESENTATION_DESIGN.run(deck(), chart=intent)
    build.assert_not_called()


def test_unapproved_purpose_fails_without_rendering():
    with (
        patch("app.skills.presentation_design.build") as build,
        pytest.raises(ValueError, match="unknown design purpose"),
    ):
        PRESENTATION_DESIGN.run(deck(), purpose="custom")
    build.assert_not_called()


def test_revalidates_mutated_typed_deck_before_rendering():
    original = deck()
    original.slides[0].bullets.clear()
    with (
        patch("app.skills.presentation_design.build") as build,
        pytest.raises(ValueError),
    ):
        PRESENTATION_DESIGN.run(original)
    build.assert_not_called()


@pytest.mark.parametrize("fault", ["hidden_slide", "changed_title", "out_of_bounds"])
def test_design_rejects_native_mismatch_before_chart_preview(fault):
    original = deck()
    from app.builders.pptx import build

    prs = Presentation(BytesIO(build(original)))
    slide = prs.slides[0]
    title = next(shape for shape in slide.shapes if shape.name == "Slide title")
    if fault == "hidden_slide":
        slide._element.set("show", "0")
    elif fault == "changed_title":
        title.text = "Changed"
    else:
        title.left = prs.slide_width
    output = BytesIO()
    prs.save(output)
    with (
        patch("app.skills.presentation_design.build", return_value=output.getvalue()),
        patch("app.skills.presentation_design.build_chart_preview") as preview,
        pytest.raises(ValueError, match="native presentation mismatch"),
    ):
        PRESENTATION_DESIGN.run(original, chart=ChartIntent(2, "المعرف", "المبلغ"))
    preview.assert_not_called()
