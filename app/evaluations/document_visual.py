"""Bounded raster diagnostics for builder-owned synthetic PDF documents.

These heuristics flag known faults; they do not establish text fit, semantic
fidelity, accessibility, or human visual quality. Not an upload boundary.
"""

import math
from io import BytesIO

from PIL import Image
from pypdf import PdfReader, PdfWriter

from app.builders.quality import validate
from app.providers.documents.previews import PdfPreviews

MAX_PROBE_PAGES = 6


def _has_variation(image: Image.Image) -> bool:
    return any(high - low > 8 for low, high in image.convert("RGB").getextrema())


def raster_has_variation(png: bytes, *, exclude_footer: bool = False) -> bool:
    """Catch nearly uniform rasters; optionally ignore the bottom 10 percent."""
    if not isinstance(png, bytes) or not 0 < len(png) <= 3 * 1024 * 1024:
        raise ValueError("invalid diagnostic image")
    with Image.open(BytesIO(png)) as image:
        if image.format != "PNG" or not (1 <= image.width <= 960 and 1 <= image.height <= 1440):
            raise ValueError("invalid diagnostic image")
        if exclude_footer:
            with image.crop((0, 0, image.width, max(1, image.height * 9 // 10))) as body:
                return _has_variation(body)
        return _has_variation(image)


async def inspect_document_pages(
    pdf: bytes,
    *,
    expected_pages: int,
    expected_ratio: float | None = None,
    exclude_footer: bool = False,
) -> dict:
    """Inspect generated pages with the existing process-limited rasterizer.

    A known page count is required. No inferred pagination or automatic
    deletion of pages. Footer exclusion is opt-in for a known template.
    """
    if type(expected_pages) is not int or not 1 <= expected_pages <= MAX_PROBE_PAGES:
        raise ValueError("diagnostic page limit")
    if expected_ratio is not None and (
        type(expected_ratio) not in (int, float)
        or not math.isfinite(expected_ratio)
        or expected_ratio <= 0
    ):
        raise ValueError("diagnostic page ratio")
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
        wrong_ratio = expected_ratio is not None and abs(ratio - expected_ratio) > 0.02
        if page.rotation % 360 or wrong_ratio:
            issues.append({"page": index, "code": "page_geometry"})
        writer = PdfWriter()
        writer.add_page(page)
        stream = BytesIO()
        writer.write(stream)
        preview = await previews.first_page(stream.getvalue())
        if not raster_has_variation(preview.png):
            issues.append({"page": index, "code": "near_uniform_raster"})
        elif exclude_footer and not raster_has_variation(preview.png, exclude_footer=True):
            issues.append({"page": index, "code": "near_uniform_body"})
    return {
        "pages": len(reader.pages),
        "issues": issues,
        "passed": not issues,
        "human_review": "NOT_RUN",
    }
