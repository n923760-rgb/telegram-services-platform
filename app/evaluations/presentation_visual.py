"""Conservative visual diagnostics for builder-owned synthetic presentations only.

Geometry and raster variation are not proof of text fit or human visual quality.
Never use these helpers as an uploaded-document security boundary.
"""

from io import BytesIO
from itertools import combinations

from PIL import Image
from pptx import Presentation
from pypdf import PdfReader, PdfWriter

from app.builders.quality import validate
from app.providers.documents.previews import PdfPreviews

MAX_PROBE_PAGES = 6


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


def raster_has_variation(png: bytes) -> bool:
    """Catch uniform or nearly uniform pages, regardless of background color."""
    if not isinstance(png, bytes) or not 0 < len(png) <= 3 * 1024 * 1024:
        raise ValueError("invalid diagnostic image")
    with Image.open(BytesIO(png)) as image:
        if image.format != "PNG" or not (1 <= image.width <= 960 and 1 <= image.height <= 1440):
            raise ValueError("invalid diagnostic image")
        extrema = image.convert("RGB").getextrema()
    return any(high - low > 8 for low, high in extrema)


async def inspect_pdf_pages(pdf: bytes, *, expected_pages: int) -> dict:
    """Inspect at most six generated pages using the existing bounded rasterizer."""
    if type(expected_pages) is not int or not 1 <= expected_pages <= MAX_PROBE_PAGES:
        raise ValueError("diagnostic page limit")
    reader = PdfReader(BytesIO(validate(pdf, "pdf")), strict=True)
    if len(reader.pages) != expected_pages:
        return {
            "pages": len(reader.pages),
            "issues": [{"code": "page_count"}],
            "passed": False,
            "human_review": "NOT_RUN",
        }
    issues = []
    previews = PdfPreviews()
    for index, page in enumerate(reader.pages, 1):
        ratio = float(page.mediabox.width) / float(page.mediabox.height)
        if abs(ratio - 16 / 9) > 0.02 or page.rotation % 360:
            issues.append({"page": index, "code": "page_geometry"})
        writer = PdfWriter()
        writer.add_page(page)
        stream = BytesIO()
        writer.write(stream)
        preview = await previews.first_page(stream.getvalue())
        if not raster_has_variation(preview.png):
            issues.append({"page": index, "code": "near_uniform_raster"})
    return {
        "pages": len(reader.pages),
        "issues": issues,
        "passed": not issues,
        "human_review": "NOT_RUN",
    }
