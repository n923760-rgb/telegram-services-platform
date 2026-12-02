"""Check shared geometry and five-point card content in native PPTX."""

from io import BytesIO
from itertools import combinations

import pytest
from pptx import Presentation
from pptx.util import Inches

from app.builders.pptx import build
from app.builders.pptx_layout import CARD_KINDS, card_frames, plan_slide
from app.builders.schema import Deck
from app.evaluations.presentation import inspect_native


@pytest.fixture(autouse=True)
def database():
    yield


@pytest.mark.parametrize("kind", sorted(CARD_KINDS))
@pytest.mark.parametrize("rtl", [False, True])
def test_card_frames_are_nonoverlapping_and_bounded(kind, rtl):
    frames = card_frames(kind, rtl=rtl)
    assert len(frames) == {"agenda": 3, "duo": 2, "steps": 3, "quad": 4, "five": 5, "grid": 6}[kind]
    for frame in frames:
        assert frame.x >= 0.85 and frame.y >= 1.8
        assert frame.x + frame.width <= 12.46
        assert frame.y + frame.height <= 6.66
    for a, b in combinations(frames, 2):
        assert (
            a.x + a.width <= b.x
            or b.x + b.width <= a.x
            or a.y + a.height <= b.y
            or b.y + b.height <= a.y
        )


@pytest.mark.parametrize(
    ("title", "bullets", "rtl"),
    [
        ("محاور العمل", ["الاستقبال", "التحليل", "التنفيذ", "المتابعة", "المراجعة"], True),
        ("Work topics", ["Intake", "Analysis", "Action", "Follow-up", "Review"], False),
    ],
)
def test_five_cards_preserve_source_and_order(title, bullets, rtl):
    deck = Deck.model_validate({"slides": [{"title": title, "bullets": bullets}]})
    assert plan_slide(deck.slides[0]).kind == "five"
    data = build(deck, theme="executive")
    assert inspect_native(deck, data)
    prs = Presentation(BytesIO(data))
    cards = [shape for shape in prs.slides[0].shapes if shape.name.startswith("Content card ")]
    assert [shape.text for shape in cards] == bullets
    assert (cards[0].left > cards[1].left) is rtl
    assert cards[4].width == Inches(11.6)
    for shape, frame in zip(cards, card_frames("five", rtl=rtl), strict=True):
        assert shape.left == Inches(frame.x)
        assert shape.top == Inches(frame.y)
        assert shape.width == Inches(frame.width)
        assert shape.height == Inches(frame.height)


@pytest.mark.parametrize(
    "protected", ["Record 00123", "demo@example.invalid", "https://example.invalid"]
)
def test_five_cards_fall_back_for_protected_values(protected):
    deck = Deck.model_validate(
        {"slides": [{"title": "Source", "bullets": ["One", "Two", protected, "Four", "Five"]}]}
    )
    assert plan_slide(deck.slides[0]).kind == "content"
    assert inspect_native(deck, build(deck))


def test_unknown_card_geometry_fails_closed():
    with pytest.raises(ValueError, match="unknown card layout"):
        card_frames("external")
