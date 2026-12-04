"""Native style readback for trusted builder-owned synthetic presentations.

Contrast is computed from serialized solid colors, not rendered pixels.
This is a design diagnostic, not accessibility or visual certification.
"""

from io import BytesIO

from pptx import Presentation
from pptx.enum.dml import MSO_COLOR_TYPE, MSO_FILL_TYPE

from app.builders.pptx_layout import FONT
from app.builders.quality import validate
from app.design.themes import get_theme, luminance


def _rgb(color):
    return str(color.rgb) if color.type == MSO_COLOR_TYPE.RGB else None


def _solid(fill):
    return _rgb(fill.fore_color) if fill.type == MSO_FILL_TYPE.SOLID else None


def _contrast(foreground, background):
    low, high = sorted((luminance(foreground), luminance(background)))
    return (high + 0.05) / (low + 0.05)


def _check_frame(frame, background, foreground, emit):
    for paragraph in frame.paragraphs:
        for run in paragraph.runs:
            if not run.text.strip():
                continue
            font = run.font
            if font.name != FONT:
                emit("unexpected_font")
            color = _rgb(font.color)
            if color != foreground:
                emit("unexpected_text_color")
            if color is None or background is None:
                emit("unsupported_color")
            elif _contrast(color, background) < 4.5:
                emit("low_text_contrast")
            if font.size is None or not 12 <= font.size.pt <= 48:
                emit("unexpected_font_size")


def inspect_design(data: bytes, *, theme: str) -> dict:
    palette = get_theme(theme)
    presentation = Presentation(BytesIO(validate(data, "pptx")))
    if not 1 <= len(presentation.slides) <= 30:
        raise ValueError("diagnostic slide limit")
    issues = []
    checked = 0
    for index, slide in enumerate(presentation.slides, 1):
        if len(slide.shapes) > 100:
            raise ValueError("diagnostic shape limit")
        background = _solid(slide.background.fill)
        cover = background == palette.cover
        if background not in {palette.paper, palette.cover}:
            issues.append({"slide": index, "code": "unexpected_slide_background"})
        for position, shape in enumerate(slide.shapes, 1):
            codes = set()
            name = shape.name
            if name.startswith("Card accent "):
                if _solid(shape.fill) != palette.card_accent:
                    codes.add("unexpected_accent")
            elif shape.has_table and name == "Source records":
                table = shape.table
                if len(table.rows) > 7 or len(table.columns) > 4:
                    raise ValueError("diagnostic table limit")
                checked += 1
                for row_index, row in enumerate(table.rows):
                    expected = (
                        palette.accent
                        if row_index == 0
                        else palette.table_stripe
                        if row_index % 2
                        else palette.cover_text
                    )
                    foreground = palette.cover_text if row_index == 0 else palette.dark
                    for cell in row.cells:
                        fill = _solid(cell.fill)
                        if fill != expected:
                            codes.add("unexpected_table_fill")
                        _check_frame(cell.text_frame, fill, foreground, codes.add)
            elif shape.has_text_frame and (
                name in {"Slide title", "Slide content", "Slide number"}
                or name.startswith("Content card ")
            ):
                checked += 1
                fill = background
                if name.startswith("Content card "):
                    fill = _solid(shape.fill)
                    expected = palette.card_dark if cover else palette.card_paper
                    if fill != expected:
                        codes.add("unexpected_card_fill")
                    foreground = palette.cover_text if cover else palette.dark
                elif name == "Slide title":
                    foreground = palette.cover_text if cover else palette.accent
                elif name == "Slide number":
                    foreground = palette.cover_muted if cover else palette.muted
                else:
                    foreground = palette.cover_muted if cover else palette.dark
                _check_frame(shape.text_frame, fill, foreground, codes.add)
            else:
                codes.add("unsupported_shape")
            issues.extend(
                {"slide": index, "shape": position, "code": code} for code in sorted(codes)
            )
    return {
        "passed": checked > 0 and not issues,
        "checked_shapes": checked,
        "issues": issues,
        "human_review": "NOT_RUN",
        "rendered_review": "NOT_RUN",
    }
