"""Reject readable but incomplete or altered PDF page-copy deliveries."""

from io import BytesIO

import pytest
from pypdf import PdfReader, PdfWriter
from pypdf.generic import (
    ArrayObject,
    DecodedStreamObject,
    EncodedStreamObject,
    NameObject,
    NumberObject,
    RectangleObject,
)

from app.builders import pdf_tools
from app.builders.quality import validate
from app.services.pdf_tools.test_service import records, source


@pytest.fixture(autouse=True)
def database():
    yield


def serialize(writer):
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


def rewrite(data, fault):
    reader = PdfReader(BytesIO(data))
    writer = PdfWriter()
    order = {"missing": (0,), "reordered": (1, 0), "duplicate": (0, 0)}.get(fault, (0, 1))
    for index in order:
        writer.add_page(reader.pages[index])
    page = writer.pages[0]
    if fault == "rotation":
        page.rotate(90)
    elif fault in {"crop", "media", "trim"}:
        page[NameObject("/" + fault.title() + "Box")] = RectangleObject((0, 0, 100, 100))
    elif fault == "unit":
        page[NameObject("/UserUnit")] = NumberObject(2)
    elif fault == "wrong_content":
        page[NameObject("/Contents")] = writer.pages[1].raw_get("/Contents")
    elif fault == "missing_font":
        page["/Resources"]["/Font"].clear()
    elif fault == "missing_content":
        del page[NameObject("/Contents")]
    return validate(serialize(writer), "pdf")


@pytest.mark.parametrize(
    "fault",
    [
        "missing",
        "reordered",
        "duplicate",
        "rotation",
        "crop",
        "media",
        "trim",
        "unit",
        "wrong_content",
        "missing_content",
        "missing_font",
    ],
)
def test_merged_pdf_fails_before_delivery_if_readback_differs(monkeypatch, fault):
    def corrupt(data, kind):
        assert kind == "pdf"
        return rewrite(validate(data, kind), fault)

    monkeypatch.setattr(pdf_tools, "validate", corrupt)
    with pytest.raises(pdf_tools.PdfToolError, match="file_invalid"):
        pdf_tools.build([source(("00123",)), source(("00999",))], operation="merge")


@pytest.mark.parametrize("operation", ["extract", "rotate"])
def test_selected_operations_cannot_deliver_reordered_output(monkeypatch, operation):
    data = source()
    monkeypatch.setattr(pdf_tools, "validate", lambda data, kind: rewrite(data, "reordered"))
    args = {"pages": "2,1"} if operation == "extract" else {"pages": "1", "rotation": "90"}
    with pytest.raises(pdf_tools.PdfToolError, match="file_invalid"):
        pdf_tools.build([data], operation=operation, **args)


def test_merge_reads_encoded_bytes_without_decoding_content(monkeypatch):
    first, second = source(("00123",)), source(("00999",))
    with monkeypatch.context() as context:

        def forbid(*args, **kwargs):
            raise AssertionError("page copying must not inflate uploaded streams")

        context.setattr(EncodedStreamObject, "get_data", forbid)
        data = pdf_tools.build([first, second], operation="merge")
    assert records(data) == ["00123", "00999"]


def test_ordered_content_stream_array_and_blank_page_are_preserved():
    writer = PdfWriter()
    page = writer.add_blank_page(width=200, height=300)
    streams = ArrayObject()
    for content in (b"q 1 0 0 1 10 10 cm", b"0 0 10 10 re f Q"):
        stream = DecodedStreamObject()
        stream.set_data(content)
        streams.append(writer._add_object(stream.flate_encode()))
    page[NameObject("/Contents")] = streams
    writer.add_blank_page(width=400, height=300)
    result = pdf_tools.build([serialize(writer)], operation="extract", pages="2,1")
    after = PdfReader(BytesIO(result))
    assert len(after.pages) == 2
    assert "/Contents" not in after.pages[0]
    assert isinstance(after.pages[1]["/Contents"], ArrayObject)
    assert [item.get_object().get_data() for item in after.pages[1]["/Contents"]] == [
        b"q 1 0 0 1 10 10 cm",
        b"0 0 10 10 re f Q",
    ]


def test_missing_xobject_name_is_rejected_without_decoding():
    from pypdf.generic import DictionaryObject

    from app.builders.pdf_page_content import evidence, validate_pages

    writer = PdfWriter()
    page = writer.add_blank_page(width=200, height=300)
    stream = DecodedStreamObject()
    stream.set_data(b"q Q")
    page[NameObject("/Resources")] = DictionaryObject(
        {
            NameObject("/XObject"): DictionaryObject(
                {NameObject("/Logo"): writer._add_object(stream)}
            )
        }
    )
    original = evidence(page)
    assert validate_pages(serialize(writer), [original])
    page["/Resources"]["/XObject"].clear()
    with pytest.raises(ValueError, match="mismatch"):
        validate_pages(serialize(writer), [original])
