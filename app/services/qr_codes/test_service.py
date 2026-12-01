from io import BytesIO
from types import SimpleNamespace
from zipfile import ZipFile

import cv2
import numpy as np
import pytest
from PIL import Image
from pypdf import PdfReader

from app.builders.qr_codes import build
from app.providers.storage import LocalStorage, OwnedStorage
from app.services.base import ServiceError
from app.services.qr_codes.schema import Inputs
from app.services.qr_codes.service import QrCodes
from tests.qr_codes_fixtures import decode_all, inputs


@pytest.fixture(autouse=True)
def database():
    yield


@pytest.mark.parametrize("language", ["ar", "en"])
async def test_single_native_pdf_decodes_literal_payload_without_ai(tmp_path, language):
    service = QrCodes()
    service.runtime = SimpleNamespace(storage=OwnedStorage(LocalStorage(tmp_path), 1), ai=None)
    values = inputs(language=language, entries="موقعي|https://example.invalid/?id=00123&x=%20")
    assert service.needs_ai(values) is False
    result = await service.run(values)
    assert result.artifacts[0].filename == "qr-codes.pdf"
    content = service.runtime.storage.read(result.artifacts[0].key)
    assert len(PdfReader(BytesIO(content)).pages) == 1
    assert decode_all(content, 1) == [values["entries"].partition("|")[2]]


def _decode_png(data):
    with Image.open(BytesIO(data)) as image:
        pixels = np.array(image)
    assert set(np.unique(pixels)) == {0, 255}
    assert (
        (pixels[:32] == 255).all()
        and (pixels[-32:] == 255).all()
        and (pixels[:, :32] == 255).all()
        and (pixels[:, -32:] == 255).all()
    )
    decoded, points, _ = cv2.QRCodeDetectorAruco().detectAndDecode(pixels)
    assert points is not None
    return decoded


@pytest.mark.parametrize("count", [1, 7, 24])
async def test_png_download_decodes_all_payloads_in_input_order(tmp_path, count):
    service = QrCodes()
    service.runtime = SimpleNamespace(storage=OwnedStorage(LocalStorage(tmp_path), 1), ai=None)
    payloads = (
        [" مرحبًا ١٢٣ ", "https://example.invalid/?id=00123", "A|B", "00123"]
        + [f"Reference {number:05d}" for number in range(20)]
    )[:count]
    values = inputs(format="png", entries="\n".join(f"नाम|{payload}" for payload in payloads))
    result = await service.run(values)
    (artifact,) = result.artifacts
    data = service.runtime.storage.read(artifact.key)
    if count == 1:
        assert (artifact.filename, artifact.mime) == ("qr-code.png", "image/png")
        assert _decode_png(data) == payloads[0]
    else:
        assert (artifact.filename, artifact.mime) == ("qr-codes.zip", "application/zip")
        with ZipFile(BytesIO(data)) as archive:
            assert archive.namelist() == [f"qr-{index:02d}.png" for index in range(1, count + 1)]
            assert [_decode_png(archive.read(name)) for name in archive.namelist()] == payloads


def test_batch_pagination_duplicates_unicode_and_spaces_are_literal():
    payloads = [
        "00123",
        " مرحبًا ١٢٣ ",
        "A|B",
        "https://example.invalid/?id=00001",
        "00123",
        "x" * 240,
        "Long label",
    ]
    values = Inputs.parse(
        inputs(entries="\n".join(f"عنوان {i}|{v}" for i, v in enumerate(payloads)))
    )
    content = build(values)
    assert len(PdfReader(BytesIO(content)).pages) == 2
    assert decode_all(content, 7) == payloads


def test_maximum_batch_all_symbols_read_back_in_source_order():
    payloads = [f"https://example.invalid/product/{i:05d}" for i in range(24)]
    values = Inputs.parse(inputs(entries="\n".join(f"{i}|{v}" for i, v in enumerate(payloads))))
    content = build(values)
    assert len(PdfReader(BytesIO(content)).pages) == 4
    assert decode_all(content, 24) == payloads


@pytest.mark.parametrize("language", ["ar", "en"])
@pytest.mark.parametrize("payload", ["https://example.com/?id=00123", "00123", " مرحبًا ١٢٣ "])
def test_bare_content_gets_localized_label_and_preserves_exact_payload(language, payload):
    values = Inputs.parse(inputs(language=language, entries=payload))
    label, actual = values.rows()[0]
    assert label == ("رمز 1" if language == "ar" else "QR 1")
    assert actual == payload
    assert decode_all(build(values), 1) == [payload]


def test_mixed_named_and_bare_rows_keep_order_and_literal_content():
    values = Inputs.parse(inputs(entries="00123\nNamed|A|B\nhttps://example.com/?id=00001"))
    assert values.rows() == [
        ("QR 1", "00123"),
        ("Named", "A|B"),
        ("QR 3", "https://example.com/?id=00001"),
    ]
    assert decode_all(build(values), 3) == ["00123", "A|B", "https://example.com/?id=00001"]


@pytest.mark.parametrize(
    "changes",
    [
        {"entries": ""},
        {"entries": "   "},
        {"entries": "|data"},
        {"entries": "Label|"},
        {"entries": "Label|data\n"},
        {"entries": "\n".join("L|v" for _ in range(25))},
        {"entries": "L|" + "ع" * 121},
        {"entries": "L|" + "a" * 241},
        {"entries": "a" * 241},
        {"entries": "ع" * 121},
        {"entries": "a" * 41 + "|v"},
        {"entries": "L|a\x00b"},
        {"entries": "L|a\rb"},
        {"entries": "L|a\u202eb"},
        {"language": "xx"},
        {"format": "other"},
        {"extra": "ignored"},
    ],
)
def test_invalid_input_rejected_before_reservation(changes):
    with pytest.raises(ServiceError, match="input_invalid"):
        QrCodes.needs_ai(inputs(**changes))
