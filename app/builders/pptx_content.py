"""Read back builder-owned PowerPoint content before exporting a companion PDF.

Compare native roles and ordered text with the validated plan. Only the known
renderer-specific soft breaks and direction marks are expected, never stripped
from customer text. This is not semantic or visual qualification.
"""

from io import BytesIO

from pptx import Presentation
from pptx.oxml.ns import qn

from app.builders.pptx import SLIDE_H, SLIDE_W, _reading_rtl, _wrap_contact_and_date
from app.builders.pptx_layout import CARD_KINDS, plan_slide
from app.builders.quality import validate
from app.builders.schema import Deck
from app.builders.word import DATE_TOKEN, INLINE_LTR


def _native_text(text):
    if _reading_rtl(text):
        text = INLINE_LTR.sub(
            lambda match: (
                "\u200e" + match[0] + "\u200e" if DATE_TOKEN.match(match[0]) else match[0]
            ),
            text,
        )
    return text.replace("\n", "\v")


def _paragraphs(shape):
    return [paragraph.text for paragraph in shape.text_frame.paragraphs]


def inspect_pptx_content(deck: Deck, data: bytes) -> bool:
    """Return false on native content mismatch; package errors propagate safely."""
    presentation = Presentation(BytesIO(validate(data, "pptx")))
    if (presentation.slide_width, presentation.slide_height) != (SLIDE_W, SLIDE_H):
        return False
    if len(presentation.slides) != len(deck.slides):
        return False
    for index, (source, slide) in enumerate(zip(deck.slides, presentation.slides, strict=True)):
        if slide._element.get("show") in {"0", "false"}:
            return False
        layout = plan_slide(source, cover_candidate=index == 0 and len(deck.slides) > 1)
        expected = {"Slide title": [_native_text(source.title)]}
        if source.table is None:
            if layout.kind in CARD_KINDS:
                for number, bullet in enumerate(source.bullets, 1):
                    expected[f"Content card {number}"] = [_native_text(bullet)]
                    expected[f"Card accent {number}"] = [""]
            else:
                bullets = [
                    _wrap_contact_and_date(text, layout.body_size)
                    if _reading_rtl(text) and layout.kind not in {"cover", "agenda"}
                    else text
                    for text in source.bullets
                ]
                expected["Slide content"] = [_native_text(text) for text in bullets]
        expected["Slide number"] = [f"{index + 1} / {len(deck.slides)}"]
        seen = set()
        table_seen = False
        for shape in slide.shapes:
            # A valid text payload is not deliverable if its frame is hidden or off-slide.
            if (
                shape.left < 0
                or shape.top < 0
                or shape.width <= 0
                or shape.height <= 0
                or shape.left + shape.width > SLIDE_W
                or shape.top + shape.height > SLIDE_H
                or shape.rotation != 0
                or any(
                    node.get("hidden") in {"1", "true"}
                    for node in shape._element.iter(qn("p:cNvPr"))
                )
            ):
                return False
            if shape.name in seen:
                return False
            seen.add(shape.name)
            if shape.has_table:
                if shape.name != "Source records" or table_seen or source.table is None:
                    return False
                table_seen = True
                order = range(len(source.table.columns))
                if _reading_rtl(" ".join(source.table.columns)):
                    order = order[::-1]
                wanted = [
                    [_native_text(row[column]) for column in order]
                    for row in [source.table.columns, *source.table.rows]
                ]
                actual = [[cell.text for cell in row.cells] for row in shape.table.rows]
                if actual != wanted:
                    return False
            elif (
                shape.name not in expected
                or not shape.has_text_frame
                or _paragraphs(shape) != expected[shape.name]
            ):
                return False
        if seen != (set(expected) | ({"Source records"} if source.table else set())):
            return False
        if table_seen != (source.table is not None):
            return False
    return True
