"""Approved design tokens and native presentation serialization."""

from io import BytesIO

import pytest
from pptx import Presentation
from pptx.oxml.ns import qn

from app.builders.pptx import build
from app.builders.schema import Deck
from app.design.themes import DEFAULT_THEME, THEMES, get_theme, text_contrast
from app.evaluations.presentation import inspect_native


@pytest.fixture(autouse=True)
def database():
    yield


def reference_deck():
    return Deck.model_validate(
        {
            "slides": [
                {"title": "تقرير الأعمال", "bullets": ["مراجعة حالة الطلبات"]},
                {"title": "الإجراءات", "bullets": ["مراجعة البيانات", "التحقق من المستندات"]},
                {
                    "title": "حالة المخزون",
                    "table": {
                        "columns": ["المعرف", "الكمية"],
                        "rows": [["00017", "12"], ["00123", "28"]],
                    },
                },
            ]
        }
    )


@pytest.mark.parametrize("name", tuple(THEMES))
def test_all_text_color_pairs_meet_contrast_floor(name):
    ratios = text_contrast(get_theme(name))
    assert len(ratios) == 9
    assert min(ratios.values()) >= 4.5


@pytest.mark.parametrize("name", tuple(THEMES))
def test_native_theme_preserves_source_and_applies_palette(name):
    theme = get_theme(name)
    deck = reference_deck()
    data = build(deck, theme=name)
    assert inspect_native(deck, data)
    prs = Presentation(BytesIO(data))
    assert str(prs.slides[0].background.fill.fore_color.rgb) == theme.cover
    assert str(prs.slides[1].background.fill.fore_color.rgb) == theme.paper
    card = next(s for s in prs.slides[1].shapes if s.name == "Content card 1")
    accent = next(s for s in prs.slides[1].shapes if s.name == "Card accent 1")
    assert str(card.fill.fore_color.rgb) == theme.card_paper
    assert str(accent.fill.fore_color.rgb) == theme.card_accent
    table = next(s.table for s in prs.slides[2].shapes if s.has_table)
    assert str(table.cell(0, 0).fill.fore_color.rgb) == theme.accent
    assert str(table.cell(1, 0).fill.fore_color.rgb) == theme.table_stripe
    border = table.cell(1, 0)._tc.tcPr.find(qn("a:lnL"))
    assert border.find(qn("a:solidFill")).find(qn("a:srgbClr")).get("val") == theme.table_border
    assert not any(shape.shape_type == 13 for slide in prs.slides for shape in slide.shapes)


def test_default_is_original_and_registry_is_closed():
    assert DEFAULT_THEME == "evergreen"
    assert get_theme(DEFAULT_THEME).accent == "176B55"
    assert get_theme(DEFAULT_THEME).paper == "F7FAF8"
    with pytest.raises(TypeError):
        THEMES["unapproved"] = get_theme(DEFAULT_THEME)
    with pytest.raises(ValueError, match="unknown design theme"):
        build(reference_deck(), theme="unapproved")


def test_theme_choice_does_not_leak_between_builds():
    deck = reference_deck()
    build(deck, theme="editorial")
    prs = Presentation(BytesIO(build(deck)))
    assert str(prs.slides[0].background.fill.fore_color.rgb) == get_theme(DEFAULT_THEME).cover
