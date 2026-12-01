"""Paired delivery failures must not leave a partial artifact package."""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.providers.documents.base import DocumentError
from app.providers.documents.rendering import DeckFiles
from app.providers.storage import LocalStorage, OwnedStorage
from app.services.base import ServiceError
from app.services.document_results import deck_pdf_result

REVIEWS = {"ar": "عرض", "en": "Deck"}


async def test_pair_save_failure_removes_first_artifact(tmp_path, monkeypatch):
    storage = OwnedStorage(LocalStorage(tmp_path), 1)
    original = storage.save

    def save(filename, data, mime):
        if filename == "result.pdf":
            raise OSError("synthetic storage failure")
        return original(filename, data, mime)

    monkeypatch.setattr(storage, "save", save)
    renderer = SimpleNamespace(deck_pdf=AsyncMock(return_value=DeckFiles(b"pptx", b"pdf")))
    runtime = SimpleNamespace(presentation_renderer=renderer, storage=storage)
    with pytest.raises(OSError, match="synthetic storage failure"):
        await deck_pdf_result(runtime, object(), reviews=REVIEWS)
    assert storage.storage.usage(1)[1] == 0
    renderer.deck_pdf.assert_awaited_once()


async def test_renderer_failure_saves_nothing(tmp_path):
    storage = OwnedStorage(LocalStorage(tmp_path), 1)
    renderer = SimpleNamespace(
        deck_pdf=AsyncMock(side_effect=DocumentError("document_render_timeout"))
    )
    runtime = SimpleNamespace(presentation_renderer=renderer, storage=storage)
    with pytest.raises(ServiceError, match="document_render_timeout"):
        await deck_pdf_result(runtime, object(), reviews=REVIEWS)
    assert storage.storage.usage(1)[1] == 0


async def test_missing_renderer_does_not_fall_back_to_partial_delivery():
    with pytest.raises(ServiceError, match="document_render_unavailable"):
        await deck_pdf_result(SimpleNamespace(), object(), reviews=REVIEWS)
