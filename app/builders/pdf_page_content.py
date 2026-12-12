"""Bounded readback of page-copy output without decoding uploaded content streams."""

from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from math import isclose

from pypdf import PdfReader
from pypdf.generic import ArrayObject, NullObject, StreamObject


@dataclass(frozen=True)
class PageEvidence:
    boxes: tuple[tuple[float, ...], ...]
    rotation: int
    user_unit: float
    streams: tuple[tuple[bytes, tuple[str, ...]], ...]
    resources: tuple[tuple[str, tuple[str, ...]], ...]


def _value(mapping, key, default=None):
    value = mapping.get(key)
    value = value.get_object() if value is not None else None
    return default if value is None or isinstance(value, NullObject) else value


def _stream_evidence(page):
    contents = _value(page, "/Contents")
    if contents is None:
        return ()
    streams = contents if isinstance(contents, ArrayObject) else [contents]
    result = []
    for entry in streams:
        stream = entry.get_object()
        if not isinstance(stream, StreamObject):
            raise ValueError("invalid PDF page content stream")
        filters = _value(stream, "/Filter")
        filters = filters if isinstance(filters, ArrayObject) else [filters] if filters else []
        # pypdf's pinned StreamObject stores the original encoded bytes here.
        # get_data()/get_contents() may decompress untrusted input. Page-copying
        # does not need decompression, so compare the original stream bytes.
        result.append((sha256(stream._data).digest(), tuple(str(f.get_object()) for f in filters)))
    return tuple(result)


def _resource_names(page):
    # Content references resources by name; missing fonts or XObjects can make
    # unchanged encoded streams render incorrectly. Do not decode resources.
    resources = _value(page, "/Resources", {})
    result = []
    for category in (
        "/Font",
        "/XObject",
        "/ExtGState",
        "/ColorSpace",
        "/Pattern",
        "/Shading",
        "/Properties",
    ):
        mapping = _value(resources, category, {})
        result.append((category, tuple(sorted(str(key) for key in mapping))))
    return tuple(result)


def evidence(page, rotation=None):
    media = page["/MediaBox"]
    crop = _value(page, "/CropBox", media)
    boxes = (
        media,
        crop,
        *(_value(page, key, crop) for key in ("/BleedBox", "/TrimBox", "/ArtBox")),
    )
    return PageEvidence(
        tuple(tuple(float(value.get_object()) for value in box) for box in boxes),
        _value(page, "/Rotate", 0) if rotation is None else rotation,
        float(_value(page, "/UserUnit", 1)),
        _stream_evidence(page),
        _resource_names(page),
    )


def validate_pages(data: bytes, expected: list[PageEvidence]) -> bytes:
    """Verify count, ordering, encoded content streams and intended page geometry."""
    reader = PdfReader(BytesIO(data), strict=True)
    if len(reader.pages) != len(expected):
        raise ValueError("generated PDF page count mismatch")
    for page, original in zip(reader.pages, expected, strict=True):
        actual = evidence(page)
        if (
            actual.rotation != original.rotation
            or actual.user_unit != original.user_unit
            or actual.streams != original.streams
            or actual.resources != original.resources
            or any(
                len(a) != len(b)
                or any(
                    not isclose(x, y, rel_tol=0, abs_tol=0.001) for x, y in zip(a, b, strict=True)
                )
                for a, b in zip(actual.boxes, original.boxes, strict=True)
            )
        ):
            raise ValueError("generated PDF page content or geometry mismatch")
    return data
