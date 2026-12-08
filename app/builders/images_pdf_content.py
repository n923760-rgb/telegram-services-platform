"""Read back the exact pages emitted by the native image PDF builder."""

from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from math import isclose

from pypdf import PdfReader

# This is the deliberately narrow ReportLab image-only page program. Do not
# accept arbitrary PDF drawing instructions in place of the expected image.
OPERATORS = (b"cm", b"BT", b"Tf", b"TL", b"ET", b"q", b"cm", b"Do", b"Q")
POINT_TOLERANCE = 0.002


@dataclass(frozen=True)
class PageEvidence:
    size: tuple[int, int]
    digest: bytes
    page_size: tuple[float, float]
    placement: tuple[float, float, float, float, float, float]


def _matches(actual, expected):
    return len(actual) == len(expected) and all(
        isclose(float(a), b, rel_tol=0, abs_tol=POINT_TOLERANCE)
        for a, b in zip(actual, expected, strict=True)
    )


def validate_content(data: bytes, expected: list[PageEvidence]) -> bytes:
    """Fail closed on changed order, pixels, page geometry or drawing program."""
    # Only use this with our own bounded serialized output, never an uploaded PDF.
    reader = PdfReader(BytesIO(data), strict=True)
    if len(reader.pages) != len(expected):
        raise ValueError("generated image PDF page count mismatch")
    for page, evidence in zip(reader.pages, expected, strict=True):
        bounds = (0, 0, *evidence.page_size)
        if (
            not _matches(page.mediabox, bounds)
            or not _matches(page.cropbox, bounds)
            or page.rotation != 0
            or page.get("/UserUnit", 1) != 1
            or page.get("/Annots")
        ):
            raise ValueError("generated image PDF page geometry mismatch")

        operations = page.get_contents().operations
        if (
            tuple(op for _, op in operations) != OPERATORS
            or not _matches(operations[0][0], (1, 0, 0, 1, 0, 0))
            or not _matches(operations[6][0], evidence.placement)
            or len(operations[7][0]) != 1
        ):
            raise ValueError("generated image PDF drawing mismatch")

        image = page["/Resources"]["/XObject"][operations[7][0][0]].get_object()
        if (
            image.get("/Subtype") != "/Image"
            or image.get("/ColorSpace") != "/DeviceRGB"
            or image.get("/BitsPerComponent") != 8
            or (image.get("/Width"), image.get("/Height")) != evidence.size
            or any(key in image for key in ("/SMask", "/Mask", "/Decode", "/ImageMask"))
        ):
            raise ValueError("generated image PDF image properties mismatch")
        pixels = image.get_data()
        if (
            len(pixels) != 3 * evidence.size[0] * evidence.size[1]
            or sha256(pixels).digest() != evidence.digest
        ):
            raise ValueError("generated image PDF pixel mismatch")
    return data
