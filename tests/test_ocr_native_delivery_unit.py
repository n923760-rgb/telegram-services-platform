"""Native OCR output checks without live provider calls or database access."""

from io import BytesIO

import pytest
from docx import Document
from pydantic import ValidationError

from app.providers.documents.base import Recognition
from app.services.base import ServiceError
from app.services.image_to_text import service as module
from app.services.image_to_text.schema import Extracted
from tests.test_ocr_artifact_cleanup_unit import prepare


@pytest.fixture(autouse=True)
def database():
    yield


@pytest.mark.parametrize("mutation", ["corrupt", "omitted", "changed", "extra", "whitespace"])
async def test_mismatched_editable_transcription_never_saves_either_result(
    tmp_path, monkeypatch, mutation
):
    service, store, source, text, ai = prepare(tmp_path)
    original = module.build

    def changed(*args, **kwargs):
        if mutation == "corrupt":
            return b"corrupt docx"
        document = Document(BytesIO(original(*args, **kwargs)))
        body = document.paragraphs[1]
        if mutation == "omitted":
            body._p.getparent().remove(body._p)
        elif mutation == "changed":
            body.text = body.text.replace("00123", "123", 1)
        elif mutation == "extra":
            document.add_paragraph("Invented approval")
        else:
            body.text = body.text.replace(" | ", "|", 1)
        output = BytesIO()
        document.save(output)
        return output.getvalue()

    monkeypatch.setattr(module, "build", changed)
    with pytest.raises(ServiceError, match="provider_invalid"):
        await service.run({"images": [source.key]})
    assert store.storage.usage(1)[1] == 1
    ai.extract.assert_awaited_once()


@pytest.mark.parametrize("invalid", ["\x00", "\x0b", "\ud800", "\ufffe"])
def test_invalid_transcription_characters_are_rejected(invalid):
    with pytest.raises(ValidationError):
        Extracted(readable=True, confidence=0.99, text="Order" + invalid + "00123")


async def test_revalidates_injected_unsafe_short_text_before_storage(tmp_path):
    service, store, source, _, ai = prepare(tmp_path)
    ai.extract.return_value = Extracted.model_construct(
        readable=True, confidence=0.99, text="Order\x00 00123"
    )
    with pytest.raises(ServiceError, match="ocr_unclear"):
        await service.run({"images": [source.key]})
    assert store.storage.usage(1)[1] == 1
    ai.extract.assert_awaited_once()


async def test_invalid_native_transcription_is_not_forwarded_to_ai(tmp_path):
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    service, store, source, _, ai = prepare(tmp_path)
    service.runtime.documents = SimpleNamespace(
        recognize=AsyncMock(return_value=Recognition("Order\x00 00123", 0.99))
    )
    with pytest.raises(ServiceError, match="ocr_unclear"):
        await service.run({"images": [source.key]})
    assert store.storage.usage(1)[1] == 1
    ai.extract.assert_not_awaited()


async def test_revalidates_reviewed_native_transcription(tmp_path):
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    service, store, source, _, ai = prepare(tmp_path)
    service.runtime.documents = SimpleNamespace(
        recognize=AsyncMock(return_value=Recognition("Order 00123", 0.99))
    )
    ai.review_candidate = AsyncMock(
        return_value=Extracted.model_construct(readable=True, confidence=2, text="Order 00123")
    )
    with pytest.raises(ServiceError, match="ocr_unclear"):
        await service.run({"images": [source.key]})
    assert store.storage.usage(1)[1] == 1
    ai.review_candidate.assert_awaited_once()
    ai.extract.assert_not_awaited()


@pytest.mark.parametrize("kind", ["PNG", "WEBP"])
@pytest.mark.parametrize("native", [False, True])
async def test_animated_input_is_not_silently_transcribed_as_first_frame(tmp_path, kind, native):

    from PIL import Image

    from app.providers.documents.tesseract import TesseractDocuments

    service, store, source, _, ai = prepare(tmp_path)
    with Image.open(BytesIO(store.read(source.key))) as first:
        second = first.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        output = BytesIO()
        first.save(output, kind, save_all=True, append_images=[second], duration=200, loop=0)
    data = output.getvalue()
    with Image.open(BytesIO(data)) as picture:
        assert picture.n_frames == 2
    artifact = store.save("animated." + kind.lower(), data, "image/" + kind.lower())
    if native:
        service.runtime.documents = TesseractDocuments()
    else:
        service.runtime.documents = None
    with pytest.raises(ServiceError, match="file_invalid"):
        await service.run({"images": [artifact.key]})
    ai.extract.assert_not_awaited()
    assert store.storage.usage(1)[1] == 2
