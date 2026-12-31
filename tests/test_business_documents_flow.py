"""Business-document lifecycle checks with the disposable tests database fixture."""

from io import BytesIO

import pytest
from docx import Document
from pypdf import PdfReader
from sqlalchemy import func, select

from app.core.db import sessions
from app.core.models import CostHold, CostUsage, Order, Service
from app.core.settings import config
from app.orders.engine import submit
from app.providers.documents.base import DocumentError
from app.providers.storage import LocalStorage
from app.services.base import ServiceError
from app.services.business_documents.test_service import inputs
from app.wallet.ledger import balance
from app.workers.runner import execute_job
from tests.test_foundation import fund, job_for
from tests.test_real_services import Delivery
from tests.word_pdf_fixtures import renderer


async def prepare(tmp_path, monkeypatch):
    from app.providers import runtime

    def no_provider():
        raise AssertionError("Native business documents must not construct AI")

    monkeypatch.setattr(runtime, "provider", no_provider)
    monkeypatch.setattr(runtime, "LibreOfficeDocuments", renderer)
    monkeypatch.setattr(config(), "admin_ids", [1])
    monkeypatch.setattr(config(), "ai_enabled", False)
    monkeypatch.setattr(config(), "document_visual_review", False)
    monkeypatch.setattr(config(), "storage_root", tmp_path)
    await fund()
    async with sessions.begin() as db:
        service = await db.get(Service, "business_documents")
        assert not service.enabled
        service.enabled = True
        price = service.price_halala
    return Delivery(LocalStorage(tmp_path)), price


@pytest.mark.parametrize("kind", ["quotation", "proposal", "invoice"])
async def test_actual_native_pair_delivery_and_single_capture(tmp_path, monkeypatch, kind):
    delivery, price = await prepare(tmp_path, monkeypatch)
    oid = await submit(1, "business_documents", inputs(kind), price, "business-pilot")
    jid = await job_for(oid)
    await execute_job({"delivery": delivery}, str(jid))
    await execute_job({"delivery": delivery}, str(jid))
    files = dict(delivery.files)
    assert list(files) == [f"{kind}.docx", f"{kind}.pdf"]
    assert len(delivery.results) == 1
    native = Document(BytesIO(files[f"{kind}.docx"]))
    assert "00017" in "\n".join(p.text for p in native.paragraphs)
    if kind in {"quotation", "invoice"}:
        assert native.tables[0].cell(1, 3).text == "376.50"
        assert "377.20" in "\n".join(p.text for p in native.paragraphs)
    else:
        assert "Editable report" in [p.text for p in native.paragraphs]
    assert len(PdfReader(BytesIO(files[f"{kind}.pdf"])).pages) >= 1
    async with sessions() as db:
        assert (await db.get(Order, oid)).status == "completed"
        assert await db.scalar(select(func.count(CostUsage.id))) == 0
        assert await db.scalar(select(func.count(CostHold.id))) == 0
        funds = await balance(db, 1)
        assert (funds.available, funds.reserved) == (1000 - price, 0)
    assert not list(tmp_path.glob("[0-9]*/*/*"))


async def test_renderer_failure_releases_and_delivers_nothing(tmp_path, monkeypatch):
    from app.providers.documents.libreoffice import LibreOfficeDocuments

    delivery, price = await prepare(tmp_path, monkeypatch)

    async def fail(*args, **kwargs):
        raise DocumentError("document_render_invalid")

    monkeypatch.setattr(LibreOfficeDocuments, "word_pdf", fail)
    oid = await submit(1, "business_documents", inputs(), price, "business-failure")
    await execute_job({"delivery": delivery}, str(await job_for(oid)))
    async with sessions() as db:
        assert (await db.get(Order, oid)).status == "failed"
        funds = await balance(db, 1)
        assert (funds.available, funds.reserved) == (1000, 0)
    assert not delivery.files


async def test_invalid_request_cannot_reserve_for_any_customer(tmp_path, monkeypatch):
    _, price = await prepare(tmp_path, monkeypatch)
    await fund(2)
    for user in (1, 2):
        with pytest.raises(ServiceError):
            await submit(
                user,
                "business_documents",
                inputs(entries="Item | -1 | 1.00"),
                price,
                "business-reject",
            )
    async with sessions() as db:
        assert await db.scalar(select(func.count(Order.id))) == 0
        for user in (1, 2):
            funds = await balance(db, user)
            assert (funds.available, funds.reserved) == (1000, 0)
