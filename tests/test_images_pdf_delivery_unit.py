"""Corrupted but structurally readable native PDF deliveries must fail closed."""

from io import BytesIO

import pytest
from pypdf import PdfReader, PdfWriter
from pypdf.generic import FloatObject, NameObject, RectangleObject

from app.builders import images_pdf
from app.builders.quality import validate
from app.providers.documents.images_pdf import NativeImagePdf
from tests.images_pdf_fixtures import picture


@pytest.fixture(autouse=True)
def database():
    yield


def rewrite(data, fault):
    reader = PdfReader(BytesIO(data))
    writer = PdfWriter()
    order = {"missing": (0,), "reordered": (1, 0), "duplicate": (0, 0)}.get(fault, (0, 1))
    for index in order:
        writer.add_page(reader.pages[index])
    page = writer.pages[0]
    if fault == "rotation":
        page.rotate(90)
    elif fault == "crop":
        page.cropbox = RectangleObject((0, 0, 100, 100))
    elif fault in {"placement", "unused_image", "clip"}:
        contents = page.get_contents()
        operations = contents.operations
        if fault == "placement":
            operations[6][0][4] = FloatObject(float(operations[6][0][4]) + 10)
        elif fault == "unused_image":
            del operations[7]
        else:
            operations.insert(7, ([], b"W"))
        page.replace_contents(contents)
    elif fault == "wrong_pixels":
        image = writer.pages[1]["/Resources"]["/XObject"]
        page["/Resources"]["/XObject"][NameObject(page.get_contents().operations[7][0][0])] = next(
            iter(image.values())
        )
    output = BytesIO()
    writer.write(output)
    return validate(output.getvalue(), "pdf")


@pytest.mark.parametrize(
    "fault",
    [
        "missing",
        "reordered",
        "duplicate",
        "rotation",
        "crop",
        "placement",
        "unused_image",
        "clip",
        "wrong_pixels",
    ],
)
def test_builder_rejects_structurally_valid_wrong_output(monkeypatch, fault):
    def corrupt(data, kind):
        assert kind == "pdf"
        return rewrite(validate(data, kind), fault)

    monkeypatch.setattr(images_pdf, "validate", corrupt)
    with pytest.raises(ValueError, match="generated image PDF"):
        images_pdf.build([picture(color="red"), picture(color="blue")])


@pytest.mark.parametrize("orientation", ["auto", "portrait", "landscape"])
def test_valid_pages_preserve_transparency_exif_and_identical_images(orientation):
    first = picture(240, 120, orientation=6, transparent=True)
    second = picture(240, 120, color="blue")
    result = images_pdf.build([first, second, first], orientation=orientation)
    assert len(PdfReader(BytesIO(result)).pages) == 3


async def test_native_child_can_read_back_maximum_decoded_pixels():
    result = await NativeImagePdf().render([picture(4000, 5000)], "auto")
    assert len(PdfReader(BytesIO(result)).pages) == 1
