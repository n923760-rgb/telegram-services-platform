from io import BytesIO
from zipfile import ZipFile

import pytest
from pypdf import PdfReader
from sqlalchemy import func, select

from app.core.db import sessions
from app.core.models import CostUsage, Job, Ledger, Order
from app.orders.engine import submit
from app.providers.storage import LocalStorage
from app.services.base import ServiceError
from app.wallet.ledger import balance
from app.workers.runner import execute_job
from tests.qr_codes_fixtures import inputs
from tests.test_direct_documents import prepare
from tests.test_foundation import job_for
from tests.test_real_services import Delivery


@pytest.mark.parametrize("failure", [False, True])
@pytest.mark.parametrize("entries", ["Item|00123", "https://example.com/?id=00123"])
async def test_qr_capture_once_or_release_without_ai(tmp_path, monkeypatch, failure, entries):
    from app.services.qr_codes import service

    price = await prepare(tmp_path, monkeypatch, "qr_codes")
    if failure:

        def broken(*args):
            raise ValueError("synthetic render failure")

        monkeypatch.setattr(service, "build", broken)
    delivery = Delivery(LocalStorage(tmp_path))
    oid = await submit(1, "qr_codes", inputs(entries=entries), price, "qr-order")
    jid = str(await job_for(oid))
    await execute_job({"delivery": delivery}, jid)
    await execute_job({"delivery": delivery}, jid)
    async with sessions() as db:
        assert (await db.get(Order, oid)).status == ("failed" if failure else "completed")
        funds = await balance(db, 1)
        assert funds.reserved == 0 and funds.available == (1000 if failure else 1000 - price)
        assert await db.scalar(select(func.count(CostUsage.id))) == 0
        assert await db.scalar(select(func.count(Ledger.id)).where(Ledger.kind == "capture")) == (
            0 if failure else 1
        )
    if not failure:
        assert len(delivery.files) == 1
        assert len(PdfReader(BytesIO(delivery.files[0][1])).pages) == 1


async def test_png_batch_delivered_once_and_settled_without_provider(tmp_path, monkeypatch):
    price = await prepare(tmp_path, monkeypatch, "qr_codes")
    delivery = Delivery(LocalStorage(tmp_path))
    oid = await submit(
        1, "qr_codes", inputs(format="png", entries="First|00123\nSecond|00017"), price, "png-batch"
    )
    jid = str(await job_for(oid))
    await execute_job({"delivery": delivery}, jid)
    await execute_job({"delivery": delivery}, jid)

    (filename, contents) = delivery.files[0][:2]
    assert len(delivery.files) == 1 and filename == "qr-codes.zip"
    with ZipFile(BytesIO(contents)) as archive:
        assert archive.namelist() == ["qr-01.png", "qr-02.png"]
    async with sessions() as db:
        assert (await db.get(Order, oid)).status == "completed"
        funds = await balance(db, 1)
        assert (funds.available, funds.reserved) == (1000 - price, 0)
        assert await db.scalar(select(func.count(CostUsage.id))) == 0


async def test_invalid_qr_does_not_reserve_credit_or_create_work(tmp_path, monkeypatch):
    price = await prepare(tmp_path, monkeypatch, "qr_codes")
    with pytest.raises(ServiceError, match="input_invalid"):
        await submit(1, "qr_codes", inputs(entries="Name|"), price, "invalid-qr")
    async with sessions() as db:
        assert (await balance(db, 1)).reserved == 0
        assert (await balance(db, 1)).available == 1000
        assert await db.scalar(select(func.count(Order.id))) == 0
        assert await db.scalar(select(func.count(Job.id))) == 0
        assert await db.scalar(select(func.count(Ledger.id)).where(Ledger.kind == "reserve")) == 0
