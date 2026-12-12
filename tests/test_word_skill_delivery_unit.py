"""Verify native content before saving a smart Word result."""

from io import BytesIO
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from docx import Document

from app.builders import word
from app.services.base import ServiceError
from app.services.text_to_office.schema import WordPlan
from app.services.text_to_office.service import TextToOffice


@pytest.fixture(autouse=True)
def database():
    yield


@pytest.mark.parametrize(
    "source", ["غير معتمد 00123", "No approval 2026-12-05", "مرجع \u200e00123"]
)
async def test_smart_word_native_delivery(source):
    plan = WordPlan.model_validate(
        {"document": {"title": "Report", "sections": [{"paragraphs": [source]}]}}
    )
    service = TextToOffice()
    storage = Mock()
    storage.save.return_value = {"key": "test", "filename": "result.docx", "mime": "docx"}
    service.runtime = SimpleNamespace(
        ai=SimpleNamespace(extract=AsyncMock(return_value=plan)), storage=storage
    )
    await service.run({"target": "word", "text": source})
    storage.save.assert_called_once()
    service.runtime.ai.extract.assert_awaited_once()


@pytest.mark.parametrize("corruption", ["missing", "changed", "invalid"])
async def test_smart_word_rejects_corrupted_native_result(monkeypatch, corruption):
    source = "غير معتمد 00123"
    plan = WordPlan.model_validate(
        {"document": {"title": "Report", "sections": [{"paragraphs": [source]}]}}
    )
    original = word.build

    def corrupt(*args, **kwargs):
        if corruption == "invalid":
            return b"not a docx"
        document = Document(BytesIO(original(*args, **kwargs)))
        body = document.paragraphs[-1]
        if corruption == "missing":
            body._p.getparent().remove(body._p)
        else:
            body.text = "معتمد 00123"
        output = BytesIO()
        document.save(output)
        return output.getvalue()

    monkeypatch.setattr(word, "build", corrupt)
    storage = Mock()
    ai = SimpleNamespace(extract=AsyncMock(return_value=plan))
    service = TextToOffice()
    service.runtime = SimpleNamespace(ai=ai, storage=storage)
    with pytest.raises(ServiceError, match="provider_invalid"):
        await service.run({"target": "word", "text": source})
    storage.save.assert_not_called()
    ai.extract.assert_awaited_once()
