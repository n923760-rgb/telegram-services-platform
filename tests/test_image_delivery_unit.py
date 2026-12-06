"""Native image candidate/preview consistency without database or live AI."""

from io import BytesIO
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from PIL import Image

from app.builders.document_image import build_candidates, inspect_candidates
from app.providers.storage import LocalStorage, OwnedStorage
from app.services.base import ServiceError
from app.services.document_image_enhancement import service as module
from app.services.document_image_enhancement.schema import Assessment
from tests.document_image_fixtures import shaded


@pytest.fixture(autouse=True)
def database():
    yield


def prepared(tmp_path, source=None):
    store = OwnedStorage(LocalStorage(tmp_path), 1)
    source = shaded() if source is None else source
    artifact = store.save("source.png", source, "image/png")
    ai = SimpleNamespace(extract=AsyncMock(return_value=Assessment(choice="contrast")))
    service = module.DocumentImageEnhancement()
    service.runtime = SimpleNamespace(storage=store, ai=ai)
    return service, store, artifact, ai, source


@pytest.mark.parametrize("large", [False, True])
def test_png_pairs_preserve_exact_source_and_candidate(large):
    source = shaded()
    if large:
        with Image.open(BytesIO(source)) as picture:
            resized = picture.resize((1800, 1200))
            output = BytesIO()
            resized.save(output, "PNG")
            source = output.getvalue()
    assert inspect_candidates(source, *build_candidates(source))


@pytest.mark.parametrize("mutation", ["corrupt", "swapped", "crop", "wrong_mime", "wrong_source"])
async def test_inconsistent_candidate_rejected_before_ai_and_storage(
    tmp_path, monkeypatch, mutation
):
    service, store, artifact, ai, source = prepared(tmp_path)
    result = list(build_candidates(source))
    if mutation == "corrupt":
        result[2] = b"invalid PNG"
    elif mutation == "swapped":
        result[3], result[5] = result[5], result[3]
    elif mutation == "crop":
        with Image.open(BytesIO(result[2])) as picture:
            output = BytesIO()
            picture.crop((0, 0, 32, 32)).save(output, "PNG")
            result[2] = output.getvalue()
    elif mutation == "wrong_mime":
        result[0], result[1] = "jpg", "image/jpeg"
    else:
        with Image.open(BytesIO(result[3])) as picture:
            picture.putpixel((0, 0), (255, 0, 0))
            output = BytesIO()
            picture.save(output, "PNG")
            result[3] = output.getvalue()
    monkeypatch.setattr(module, "build_candidates", lambda _: tuple(result))
    with pytest.raises(ServiceError, match="provider_invalid"):
        await service.run({"image": artifact.key})
    ai.extract.assert_not_awaited()
    assert store.storage.usage(1)[1] == 1


async def test_invalid_assessment_never_selects_sharpen_by_default(tmp_path):
    service, store, artifact, ai, _ = prepared(tmp_path)
    ai.extract.return_value = Assessment.model_construct(choice="untrusted")
    with pytest.raises(ServiceError, match="provider_invalid"):
        await service.run({"image": artifact.key})
    assert store.storage.usage(1)[1] == 1
    ai.extract.assert_awaited_once()


async def test_multiframe_document_not_silently_reduced_to_first_frame(tmp_path):
    with Image.open(BytesIO(shaded())) as first:
        second = first.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        output = BytesIO()
        first.save(output, "PNG", save_all=True, append_images=[second], duration=200, loop=0)
    source = output.getvalue()
    with Image.open(BytesIO(source)) as picture:
        assert picture.n_frames == 2
    service, store, artifact, ai, _ = prepared(tmp_path, source)
    with pytest.raises(ServiceError, match="input_invalid"):
        await service.run({"image": artifact.key})
    assert store.storage.usage(1)[1] == 1
    ai.extract.assert_not_awaited()
