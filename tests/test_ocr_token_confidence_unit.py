"""A strong aggregate OCR score must not hide extremely uncertain words."""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.providers.documents.base import DocumentError
from app.providers.documents.tsv import parse
from app.providers.storage import LocalStorage, OwnedStorage
from app.services.base import ServiceError
from app.services.image_to_text.schema import Extracted
from app.services.image_to_text.service import ImageToText
from tests.ocr_fixtures import printed, processor
from tests.test_local_ocr_provider import tsv


@pytest.fixture(autouse=True)
def database():
    yield


def uncertain(word, confidence):
    return tsv(
        [
            ("Reference", 99, 1),
            ("confirmation", 99, 1),
            (word, confidence, 1),
            ("approved", 99, 1),
            ("documentation", 99, 1),
        ]
    )


@pytest.mark.parametrize("word", ["not", "لا", "لم", "غير", "No", "Q"])
@pytest.mark.parametrize("confidence", [0, 49.99])
def test_uncertain_letters_cannot_be_hidden_by_high_average(word, confidence):
    with pytest.raises(DocumentError, match="ocr_unclear"):
        parse(uncertain(word, confidence))


@pytest.mark.parametrize("word", ["not", "لا", "غير"])
def test_threshold_is_not_a_rewrite_or_translation(word):
    result = parse(uncertain(word, 50))
    assert result.text == f"Reference confirmation {word} approved documentation"
    assert result.confidence > 0.9


@pytest.mark.parametrize("word", ["00123", "١٢٥٫٥٠", "A12"])
def test_numeric_threshold_remains_stricter(word):
    with pytest.raises(DocumentError, match="ocr_unclear"):
        parse(uncertain(word, 84.99))
    assert word in parse(uncertain(word, 85)).text


def test_punctuation_has_no_new_per_token_gate():
    assert parse(uncertain(".", 20)).text == "Reference confirmation . approved documentation"


async def test_actual_native_english_fixture_still_reads_exact_text():
    text = "Invoice 00123\nTotal 125.50\nDate 2026-10-09"
    result = await processor().recognize([printed(text)], "en")
    assert result.text == text


@pytest.mark.parametrize("ai_available", [False, True])
async def test_service_never_delivers_rejected_native_transcription(tmp_path, ai_available):
    store = OwnedStorage(LocalStorage(tmp_path), 1)
    file = store.save("source.png", printed(), "image/png")

    async def recognize(*args):
        return parse(uncertain("لا", 2))

    corrected = Extracted(readable=True, confidence=0.99, text="Invoice 00123")
    ai = SimpleNamespace(extract=AsyncMock(return_value=corrected), review_candidate=AsyncMock())
    service = ImageToText()
    service.runtime = SimpleNamespace(
        storage=store,
        documents=SimpleNamespace(recognize=recognize),
        ai=ai if ai_available else None,
    )
    if ai_available:
        result = await service.run({"images": [file.key]})
        assert result.text == corrected.text
        ai.extract.assert_awaited_once()
        ai.review_candidate.assert_not_awaited()
    else:
        with pytest.raises(ServiceError, match="provider_config"):
            await service.run({"images": [file.key]})
        assert store.storage.usage(1)[1] == 1
        ai.extract.assert_not_awaited()
