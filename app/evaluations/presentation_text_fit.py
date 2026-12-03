"""Estimated text fit for native builder-owned presentation frames.

Font metrics are a diagnostic, not proof of viewer rendering or clipping.
Tables, charts, decorations and arbitrary uploaded decks are out of scope.
"""

from io import BytesIO

from pptx import Presentation
from pptx.enum.text import MSO_AUTO_SIZE
from pptx.oxml.ns import qn
from pptx.util import Length

from app.builders.pptx_layout import FONT, FRAME_MARGIN, wrapped_lines
from app.builders.quality import validate

EMU_PER_POINT = 12700


def _points(value):
    return value / EMU_PER_POINT


def _frame_fit(shape):
    frame = shape.text_frame
    width = _points(shape.width - frame.margin_left - frame.margin_right)
    height = _points(shape.height - frame.margin_top - frame.margin_bottom)
    if width <= 0 or height <= 0:
        return "invalid_text_area"
    if frame.auto_size != MSO_AUTO_SIZE.NONE or frame.word_wrap is not True:
        return "unsupported_text_style"
    required = 0.0
    for paragraph in frame.paragraphs:
        if len(paragraph.text) > 2000:
            raise ValueError("diagnostic paragraph limit")
        size = paragraph.font.size
        spacing = paragraph.line_spacing
        bold = paragraph.font.bold
        if (
            size is None
            or not 8 <= size.pt <= 72
            or paragraph.font.name != FONT
            or type(bold) is not bool
            or not isinstance(spacing, Length)
            or spacing.pt <= 0
            or any(
                run.font.name != FONT
                or run.font.size != size
                or run.font.bold != bold
                for run in paragraph.runs
            )
        ):
            return "unsupported_text_style"
        # Native builder bullets reserve 20pt on the reading side. Pass
        # actual usable width to the existing planner, compensating for its
        # built-in default frame margins; do not count margins twice.
        properties = paragraph._p.pPr
        inset = 20 if properties is not None and properties.find(qn("a:buChar")) is not None else 0
        available = width - inset
        if available <= 0:
            return "invalid_text_area"
        text = paragraph.text.replace("\v", "\n").replace("\u200e", "")
        lines = wrapped_lines(text, round(size.pt), available + 2 * FRAME_MARGIN, bold=bold)
        required += (
            lines * spacing.pt
            + _points(paragraph.space_before or 0)
            + _points(paragraph.space_after or 0)
        )
    return "estimated_text_overflow" if required > height + 0.5 else None


def inspect_text_fit(data: bytes) -> dict:
    """Report known native text frames by index, never extracted content."""
    presentation = Presentation(BytesIO(validate(data, "pptx")))
    if not 1 <= len(presentation.slides) <= 30:
        raise ValueError("diagnostic slide limit")
    issues = []
    checked = 0
    skipped = 0
    for index, slide in enumerate(presentation.slides, 1):
        if len(slide.shapes) > 100:
            raise ValueError("diagnostic shape limit")
        for position, shape in enumerate(slide.shapes, 1):
            if not (
                shape.has_text_frame
                and (
                    shape.name in {"Slide title", "Slide content"}
                    or shape.name.startswith("Content card ")
                )
            ):
                skipped += 1
                continue
            if len(shape.text_frame.paragraphs) > 20:
                raise ValueError("diagnostic paragraph count limit")
            checked += 1
            issue = _frame_fit(shape)
            if issue is not None:
                issues.append({"slide": index, "shape": position, "code": issue})
    return {
        "checked_frames": checked,
        "excluded_shapes": skipped,
        "issues": issues,
        "passed": checked > 0 and not issues,
        "rendered_text_review": "NOT_RUN",
        "human_review": "NOT_RUN",
    }
