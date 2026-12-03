"""Conservative visual diagnostics for builder-owned synthetic presentations only.

Geometry and raster variation are not proof of text fit or human visual quality.
Never use these helpers as an uploaded-document security boundary.
"""

from io import BytesIO
from itertools import combinations

from pptx import Presentation

from app.builders.quality import validate
from app.evaluations.document_visual import inspect_document_pages
from app.evaluations.document_visual import raster_has_variation as raster_has_variation


def inspect_geometry(data: bytes) -> dict:
    presentation = Presentation(BytesIO(validate(data, "pptx")))
    if not 1 <= len(presentation.slides) <= 30:
        raise ValueError("invalid diagnostic slide count")
    issues = []
    for index, slide in enumerate(presentation.slides, 1):
        if len(slide.shapes) > 100:
            raise ValueError("diagnostic shape limit")
        content = []
        for position, shape in enumerate(slide.shapes, 1):
            x, y, width, height = shape.left, shape.top, shape.width, shape.height
            rect = (x, y, x + width, y + height)
            if (
                x < 0
                or y < 0
                or width <= 0
                or height <= 0
                or rect[2] > presentation.slide_width
                or rect[3] > presentation.slide_height
            ):
                issues.append({"slide": index, "shape": position, "code": "outside_slide"})
            # The card's decorative accent intentionally overlaps its own card.
            # Still check accent bounds, but compare content rectangles only.
            if not shape.name.startswith("Card accent "):
                content.append((position, rect))
        for (first, a), (second, b) in combinations(content, 2):
            if max(a[0], b[0]) < min(a[2], b[2]) and max(a[1], b[1]) < min(a[3], b[3]):
                issues.append(
                    {"slide": index, "shapes": [first, second], "code": "content_overlap"}
                )
    return {
        "slides": len(presentation.slides),
        "issues": issues,
        "passed": not issues,
        "human_review": "NOT_RUN",
    }


async def inspect_pdf_pages(pdf: bytes, *, expected_pages: int) -> dict:
    """Preserve the presentation-specific 16:9 diagnostic contract."""
    return await inspect_document_pages(pdf, expected_pages=expected_pages, expected_ratio=16 / 9)
