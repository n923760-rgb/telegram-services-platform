"""Bounded font-metric layout planning, separate from native PPTX serialization.

Measurement includes conservative width/height slack. It is not a substitute for
rendering in Microsoft PowerPoint, especially when the chosen font is substituted.
"""

import re
from dataclasses import dataclass
from functools import lru_cache

from PIL import ImageFont

FONT = "DejaVu Sans"
BODY_WIDTH = 11.6 * 72
BULLET_WIDTH = BODY_WIDTH - 24
BODY_HEIGHT = 4.85 * 72
FRAME_MARGIN = 0.1 * 72
CARD_MARGIN = 0.28
CARD_KINDS = frozenset({"agenda", "duo", "steps", "quad", "five", "grid"})


@lru_cache(maxsize=16)
def _font(size, bold=False):
    # The same fonts-dejavu-core package is required by Docker and hosted CI.
    filename = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype(filename, size=size * 4)


def wrapped_lines(text, size, width, *, bold=False):
    font = _font(size, bold)
    available = (width - 2 * FRAME_MARGIN) * 0.88
    if available <= 0:
        raise ValueError("invalid text width")
    count = 0
    for explicit_line in text.split("\n"):
        current = ""
        count += 1
        for token in re.findall(r"\S+|\s+", explicit_line):
            if font.getlength(current + token) / 4 <= available:
                current += token
                continue
            if current.strip():
                count += 1
                current = ""
            token = token.lstrip()
            for character in token:
                if font.getlength(current + character) / 4 > available:
                    count += 1
                    current = ""
                current += character
    return count


def text_height(texts, size, width, *, bold=False, gap=10):
    lines = sum(wrapped_lines(text, size, width, bold=bold) for text in texts)
    return lines * size * 1.2 + max(0, len(texts) - 1) * gap + 2 * FRAME_MARGIN + 8


@dataclass(frozen=True)
class Layout:
    kind: str
    title_size: int
    body_size: int
    row_heights: tuple[float, ...] = ()
    column_widths: tuple[float, ...] = ()


def _table_heights(rows, widths):
    return tuple(
        max(
            40,
            max(
                wrapped_lines(cell, size, width, bold=index == 0)
                for cell, width in zip(row, widths, strict=True)
            )
            * size
            * 1.2
            + 16,
        )
        for index, row in enumerate(rows)
        for size in [21 if index == 0 else 20]
    )


def _table_layout(table):
    rows = [table.columns, *table.rows]
    count = len(table.columns)
    equal = (BODY_WIDTH / count,) * count
    # Use measured source text, not character counts: Arabic/Latin glyphs and
    # identifiers have different widths. Keep at least 1.25 inches per column.
    demands = [
        max(
            _font(size, index == 0).getlength(line) / 4
            for index, row in enumerate(rows)
            for size in [21 if index == 0 else 20]
            for line in row[column].split("\n")
        )
        for column in range(count)
    ]
    weights = [max(1, demand) for demand in demands]
    remaining = BODY_WIDTH - count * 90
    weighted = tuple(90 + remaining * weight / sum(weights) for weight in weights)
    widths, heights = equal, _table_heights(rows, equal)
    # A small fixed candidate set bounds work. Keep equal widths on ties and
    # never increase the measured total height just to make columns unequal.
    for blend in (0.5, 1.0):
        candidate = tuple(
            base + blend * (target - base) for base, target in zip(equal, weighted, strict=True)
        )
        candidate_heights = _table_heights(rows, candidate)
        if sum(candidate_heights) < sum(heights):
            widths, heights = candidate, candidate_heights
    return widths, heights


@dataclass(frozen=True)
class CardFrame:
    x: float
    y: float
    width: float
    height: float


def card_frames(kind, *, rtl=False):
    """One geometry source for text measurement and native serialization."""
    if kind == "agenda":
        columns, count, y, width, height, gap = 3, 3, 3.55, 3.68, 2.35, 0.28
    elif kind == "duo":
        columns, count, y, width, height, gap = 2, 2, 2.05, 5.64, 3.35, 0.32
    elif kind == "steps":
        columns, count, y, width, height, gap = 1, 3, 1.85, 11.6, 1.36, 0.22
    elif kind == "quad":
        columns, count, y, width, height, gap = 2, 4, 1.85, 5.64, 1.98, 0.30
    elif kind in {"five", "grid"}:
        count = 5 if kind == "five" else 6
        columns, y, width, height, gap = 2, 1.85, 5.64, 1.36, 0.22
    else:
        raise ValueError("unknown card layout")
    horizontal_step = 3.96 if columns == 3 else 5.96
    frames = []
    for index in range(count):
        row, column = divmod(index, columns)
        if rtl:
            column = columns - 1 - column
        if kind == "five" and index == 4:
            frames.append(CardFrame(0.85, y + row * (height + gap), 11.6, height))
        else:
            frames.append(
                CardFrame(
                    0.85 + column * horizontal_step, y + row * (height + gap), width, height
                )
            )
    return tuple(frames)


def _cards_fit(bullets, *, kind, size):
    """Use the actual card width, inset and font weight; fall back if unsafe."""
    frames = card_frames(kind)
    if len(bullets) != len(frames):
        return False
    return all(
        len(text) <= 65
        and not re.search(r"\d|@|https?://|www\.", text, flags=re.IGNORECASE)
        and text_height(
            [text], size, (frame.width - 2 * (CARD_MARGIN - 0.1)) * 72, bold=kind == "agenda"
        )
        <= frame.height * 72
        for text, frame in zip(bullets, frames, strict=True)
    )


def plan_slide(item, *, cover_candidate=False):
    table = getattr(item, "table", None)
    if cover_candidate and table is None and len(item.bullets) <= 2:
        if (
            text_height([item.title], 42, BODY_WIDTH, bold=True) <= 1.6 * 72
            and text_height(item.bullets, 24, BODY_WIDTH) <= 1.9 * 72
        ):
            return Layout("cover", 42, 24)
    if (
        cover_candidate
        and table is None
        and len(item.bullets) == 3
        and text_height([item.title], 38, BODY_WIDTH, bold=True) <= 1.6 * 72
        and _cards_fit(item.bullets, kind="agenda", size=24)
    ):
        return Layout("agenda", 38, 24)
    if text_height([item.title], 32, BODY_WIDTH, bold=True) > 1.3 * 72:
        raise ValueError("slide title too dense; use a concise source-bound title")
    if table is not None:
        widths, heights = _table_layout(table)
        if sum(heights) > BODY_HEIGHT:
            raise ValueError("slide table too dense; split records across planned slides")
        return Layout("table", 32, 20, heights, widths)
    # Two and four concise source points have their own native card patterns.
    # Never move literal numbers, dates or contacts into decorative cards.
    if len(item.bullets) == 2 and _cards_fit(item.bullets, kind="duo", size=24):
        return Layout("duo", 32, 24)
    if len(item.bullets) == 3 and _cards_fit(item.bullets, kind="steps", size=23):
        return Layout("steps", 32, 23)
    if len(item.bullets) == 4 and _cards_fit(item.bullets, kind="quad", size=22):
        return Layout("quad", 32, 22)
    if len(item.bullets) == 5 and _cards_fit(item.bullets, kind="five", size=21):
        return Layout("five", 32, 21)
    if len(item.bullets) == 6 and _cards_fit(item.bullets, kind="grid", size=21):
        return Layout("grid", 32, 21)
    for size in (26, 24, 22, 20):
        if text_height(item.bullets, size, BULLET_WIDTH) <= BODY_HEIGHT:
            return Layout("content", 32, size)
    raise ValueError("slide body too dense; split source content across planned slides")
