import json
from datetime import UTC, datetime
from decimal import Decimal
from io import BytesIO

import pytest
from docx import Document
from pypdf import PdfReader
from sqlalchemy import func, select

from app.core.db import sessions
from app.core.models import CostHold, CostUsage, Job, Ledger, Order, Service, Setting
from app.core.settings import config
from app.ops.admin import set_service
from app.orders.engine import submit
from app.providers.documents.base import DocumentError
from app.providers.storage import LocalStorage
from app.services.base import ServiceError
from app.wallet.ledger import balance
from app.workers.runner import deliver_failures, execute_job
from tests.cv_fixtures import inputs, revision
from tests.test_cv_import_and_split_unit import cv_pdf
from tests.test_file_layers import Provider
from tests.test_foundation import fund, job_for
from tests.test_real_services import Delivery
from tests.word_pdf_fixtures import renderer


async def prepare(tmp_path, monkeypatch, source=None, responses=None):
    from app.providers import runtime

    provider = Provider(
        responses
        if responses is not None
        else [json.dumps(revision(source)), '{"accepted":true,"issues":[]}']
    )
    monkeypatch.setattr(runtime, "provider", lambda: provider)
    monkeypatch.setattr(runtime, "LibreOfficeDocuments", renderer)
    monkeypatch.setattr(config(), "ai_enabled", True)
    monkeypatch.setattr(config(), "storage_root", tmp_path)
    await fund()
    async with sessions() as db:
        assert not (await db.get(Service, "cv_formatting")).enabled
    await set_service("cv_formatting", enabled=True)
    async with sessions() as db:
        price = (await db.get(Service, "cv_formatting")).price_halala
    storage = LocalStorage(tmp_path)
    return storage, Delivery(storage), price, provider


@pytest.mark.parametrize("language", ["ar", "en", "bilingual"])
@pytest.mark.parametrize("cv_type", ["professional", "graduate", "career_change", "academic"])
async def test_cv_reviewed_native_pair_single_capture_recorded_ai_cost_and_cleanup(
    tmp_path, monkeypatch, language, cv_type
):
    source = inputs("ar" if language == "bilingual" else language) | {
        "cv_type": cv_type,
        "projects": "Project 00001",
        "publications": "Publication 00002",
        "languages": "Arabic | English",
        "research": "Research 00003",
    }
    source["language"] = language
    storage, delivery, price, provider = await prepare(tmp_path, monkeypatch, source)
    oid = await submit(1, "cv_formatting", source, price, "cv-native")
    jid = await job_for(oid)
    await execute_job({"delivery": delivery}, str(jid))
    await execute_job({"delivery": delivery}, str(jid))
    async with sessions() as db:
        assert (await db.get(Order, oid)).status == "completed"
        assert (await db.get(Job, jid)).cost_sar == Decimal(".008")
        assert await db.scalar(select(func.count(CostUsage.id))) == 2
        assert await db.scalar(select(func.count(CostHold.id))) == 2
        funds = await balance(db, 1)
        assert (funds.available, funds.reserved) == (1000 - price, 0)
    assert [name for name, _ in delivery.files] == ["cv.docx", "cv.pdf"]
    assert provider.calls == 2
    assert Document(BytesIO(delivery.files[0][1])).paragraphs[0].text == source["full_name"]
    assert "0500123456" in PdfReader(BytesIO(delivery.files[1][1])).pages[0].extract_text()
    assert not list(tmp_path.glob("[0-9]*/*/*"))


@pytest.mark.parametrize(
    "failure", ["document_render_unavailable", "document_render_timeout", "storage_quota"]
)
async def test_cv_failure_releases_without_partial_delivery(tmp_path, monkeypatch, failure):
    from app.providers.documents.libreoffice import LibreOfficeDocuments

    storage, delivery, price, provider = await prepare(tmp_path, monkeypatch)
    if failure == "storage_quota":
        original = LocalStorage.save

        def save(self, user_id, filename, data, mime):
            if filename.endswith(".pdf"):
                raise ServiceError("storage_quota")
            return original(self, user_id, filename, data, mime)

        monkeypatch.setattr(LocalStorage, "save", save)
    else:

        async def fail(*args, **kwargs):
            raise DocumentError(failure)

        monkeypatch.setattr(LibreOfficeDocuments, "word_pdf", fail)
    oid = await submit(1, "cv_formatting", inputs(), price, "cv-failure")
    await execute_job({"delivery": delivery}, str(await job_for(oid)))
    await deliver_failures({"delivery": delivery})
    await deliver_failures({"delivery": delivery})
    async with sessions() as db:
        assert (await db.get(Order, oid)).status == "failed"
        funds = await balance(db, 1)
        assert (funds.available, funds.reserved) == (1000, 0)
    assert not delivery.files and len(delivery.errors) == 1
    assert not list(tmp_path.glob("[0-9]*/*/*"))


@pytest.mark.parametrize("partial", [False, True])
async def test_cv_delivery_retry_reuses_prepared_pair_and_does_not_capture_early(
    tmp_path, monkeypatch, partial
):
    from app.providers.documents.libreoffice import LibreOfficeDocuments

    storage, delivery, price, provider = await prepare(tmp_path, monkeypatch)
    oid = await submit(1, "cv_formatting", inputs(), price, "cv-retry")
    jid = await job_for(oid)
    original = delivery.send

    async def offline(user_id, order_id, result):
        if partial:
            artifact = result.artifacts[0]
            delivery.files.append((artifact.filename, storage.read(artifact.key, user_id)))
        raise ConnectionError("synthetic delivery failure")

    monkeypatch.setattr(delivery, "send", offline)
    await execute_job({"delivery": delivery}, str(jid))
    async with sessions.begin() as db:
        assert len((await db.get(Order, oid)).result["artifacts"]) == 2
        assert (await balance(db, 1)).reserved == price
        (await db.get(Job, jid)).next_run_at = datetime.now(UTC)

    async def no_render(*args, **kwargs):
        raise AssertionError("retry must reuse prepared CV files")

    monkeypatch.setattr(LibreOfficeDocuments, "word_pdf", no_render)
    monkeypatch.setattr(delivery, "send", original)
    await execute_job({"delivery": delivery}, str(jid))
    async with sessions() as db:
        assert (await db.get(Order, oid)).status == "completed"
        assert (await balance(db, 1)).reserved == 0
    assert len(delivery.files) == (3 if partial else 2)
    assert provider.calls == 2


@pytest.mark.parametrize(
    "patch",
    [
        {"experience": None, "education": None},
        {"summary": "x" * 1001},
        {"language": "unknown"},
        {
            "language": "bilingual",
            "english": {"full_name": "Example", "contact": "0500123456", "skills": "Excel"},
        },
    ],
)
async def test_invalid_cv_never_reserves_credit(tmp_path, monkeypatch, patch):
    _, _, price, _ = await prepare(tmp_path, monkeypatch)
    with pytest.raises(ServiceError, match="input_invalid"):
        await submit(1, "cv_formatting", inputs() | patch, price, "cv-invalid")
    async with sessions() as db:
        assert await db.scalar(select(func.count(Order.id))) == 0
        assert (await balance(db, 1)).reserved == 0


@pytest.mark.parametrize(
    "responses,calls",
    [
        (["{}", "{}"], 2),
        (
            [
                json.dumps(revision()),
                '{"accepted":false,"issues":["unsupported_content"]}',
                json.dumps(revision()),
                '{"accepted":false,"issues":["meaning"]}',
            ],
            4,
        ),
    ],
)
async def test_cv_schema_or_semantic_failure_releases_once_without_files(
    tmp_path, monkeypatch, responses, calls
):
    _, delivery, price, provider = await prepare(tmp_path, monkeypatch, responses=responses)
    oid = await submit(1, "cv_formatting", inputs(), price, "cv-ai-failed")
    jid = await job_for(oid)
    await execute_job({"delivery": delivery}, str(jid))
    await execute_job({"delivery": delivery}, str(jid))
    await deliver_failures({"delivery": delivery})
    async with sessions() as db:
        order = await db.get(Order, oid)
        assert order.status == "failed" and order.error_key == "provider_invalid"
        assert (await balance(db, 1)).available == 1000 and (await balance(db, 1)).reserved == 0
        assert (await db.get(Job, jid)).cost_sar == Decimal(".004") * calls
        assert (
            await db.scalar(
                select(func.count(Ledger.id)).where(
                    Ledger.order_id == oid, Ledger.kind == "release"
                )
            )
            == 1
        )
        assert (
            await db.scalar(
                select(func.count(Ledger.id)).where(
                    Ledger.order_id == oid, Ledger.kind == "capture"
                )
            )
            == 0
        )
    assert provider.calls == calls and not delivery.files and len(delivery.errors) == 1
    assert not list(tmp_path.glob("[0-9]*/*/*"))


async def test_cv_provider_pause_blocks_before_reservation(tmp_path, monkeypatch):
    _, _, price, provider = await prepare(tmp_path, monkeypatch)
    async with sessions.begin() as db:
        db.add(Setting(key="PROVIDER_PAUSED", value={"value": True}))
    assert config().ai_enabled  # Exercise the pause branch rather than AI-off admission.
    with pytest.raises(ServiceError, match="provider_config"):
        await submit(1, "cv_formatting", inputs(), price, "cv-ai-paused")
    async with sessions() as db:
        assert await db.scalar(select(func.count(Order.id))) == 0
        assert await db.scalar(select(func.count(CostHold.id))) == 0
        assert (await balance(db, 1)).reserved == 0
    assert provider.calls == 0


async def test_lossy_pdf_rejection_releases_credit_without_counting_as_outage(
    tmp_path, monkeypatch
):
    storage, delivery, price, provider = await prepare(tmp_path, monkeypatch, responses=[])
    async with sessions.begin() as db:
        db.add(Setting(key="CIRCUIT_MIN_SAMPLES", value={"value": 1}))
    pdf = cv_pdf(["Sam Example", "Career fallback 00123"], portrait=True, replacement="يُراجع")
    source = storage.save(1, "source.pdf", pdf, "application/pdf")
    oid = await submit(
        1,
        "cv_formatting",
        {"language": "ar", "mode": "edit_pdf", "source_pdf": source.key},
        price,
        "cv-lossy-pdf",
    )
    ctx = {"delivery": delivery}
    await execute_job(ctx, str(await job_for(oid)))
    await deliver_failures(ctx)
    async with sessions() as db:
        assert (await db.get(Order, oid)).status == "failed"
        assert (await db.get(Service, "cv_formatting")).enabled
        assert await db.scalar(select(func.count(CostHold.id))) == 0
        funds = await balance(db, 1)
        assert (funds.available, funds.reserved) == (1000, 0)
    assert provider.calls == 0 and not delivery.files
    assert delivery.errors == [(1, oid, "cv_source_unreadable")]


async def test_oversized_split_import_does_not_contact_provider(tmp_path, monkeypatch):
    storage, delivery, price, provider = await prepare(tmp_path, monkeypatch, responses=[])
    async with sessions.begin() as db:
        db.add(Setting(key="CIRCUIT_MIN_SAMPLES", value={"value": 1}))
    lines = ["Sam Example", *["Career note"] * 23]
    created = inputs() | {"language": "bilingual_split", "experience": "\n".join(lines[1:])}
    with pytest.raises(ServiceError, match="cv_split_source_too_long"):
        await submit(1, "cv_formatting", created, price, "cv-split-create")
    request = {"language": "bilingual_split", "mode": "edit_text", "source_text": "\n".join(lines)}
    with pytest.raises(ServiceError, match="cv_split_source_too_long"):
        await submit(1, "cv_formatting", request, price, "cv-split-text")
    source = storage.save(1, "source.pdf", cv_pdf(lines), "application/pdf")
    oid = await submit(
        1,
        "cv_formatting",
        {"language": "bilingual_split", "mode": "edit_pdf", "source_pdf": source.key},
        price,
        "cv-split-pdf",
    )
    ctx = {"delivery": delivery}
    await execute_job(ctx, str(await job_for(oid)))
    await deliver_failures(ctx)
    async with sessions() as db:
        assert (await db.get(Service, "cv_formatting")).enabled
        assert await db.scalar(select(func.count(Order.id))) == 1
        assert await db.scalar(select(func.count(CostHold.id))) == 0
        funds = await balance(db, 1)
        assert (funds.available, funds.reserved) == (1000, 0)
    assert provider.calls == 0 and not delivery.files
    assert delivery.errors == [(1, oid, "cv_split_source_too_long")]
