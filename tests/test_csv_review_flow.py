from copy import deepcopy
from datetime import UTC, datetime
from decimal import Decimal
from io import BytesIO

import pytest
from openpyxl import load_workbook
from sqlalchemy import func, select

from app.core.db import sessions
from app.core.models import CostHold, CostUsage, Job, Order, Service
from app.core.settings import config
from app.ops.admin import set_service
from app.orders.engine import submit
from app.providers.storage import LocalStorage
from app.services.base import ServiceError
from app.wallet.ledger import balance
from app.workers.runner import deliver_failures, execute_job
from tests.csv_review_fixtures import inputs
from tests.test_foundation import fund, job_for
from tests.test_real_services import Delivery


async def prepare(tmp_path, monkeypatch):
    from app.providers import runtime

    def no_provider():
        raise AssertionError("CSV review must not construct AI")

    monkeypatch.setattr(runtime, "provider", no_provider)
    monkeypatch.setattr(config(), "ai_enabled", False)
    monkeypatch.setattr(config(), "storage_root", tmp_path)
    await fund()
    async with sessions() as db:
        assert not (await db.get(Service, "csv_review")).enabled
    await set_service("csv_review", enabled=True)
    async with sessions() as db:
        price = (await db.get(Service, "csv_review")).price_halala
    return LocalStorage(tmp_path), Delivery(LocalStorage(tmp_path)), price


@pytest.mark.parametrize("language", ["ar", "en"])
async def test_native_single_capture_zero_ai_and_cleanup(tmp_path, monkeypatch, language):
    _, delivery, price = await prepare(tmp_path, monkeypatch)
    oid = await submit(1, "csv_review", inputs(language), price, "csv-success")
    jid = await job_for(oid)
    await execute_job({"delivery": delivery}, str(jid))
    await execute_job({"delivery": delivery}, str(jid))
    async with sessions() as db:
        assert (await db.get(Order, oid)).status == "completed"
        assert (await db.get(Job, jid)).cost_sar == Decimal("0")
        assert await db.scalar(select(func.count(CostUsage.id))) == 0
        assert await db.scalar(select(func.count(CostHold.id))) == 0
        funds = await balance(db, 1)
        assert (funds.available, funds.reserved) == (1000 - price, 0)
    assert len(delivery.files) == 1 and delivery.files[0][0] == "review.xlsx"
    book = load_workbook(BytesIO(delivery.files[0][1]))
    assert book["Data"]["A4"].value == "00123" and book["Data"]["C5"].value == "0"
    assert book["Source"]["B4"].value == " أحمد " and book["Review"]["C6"].value == 1
    assert [book["Columns"].cell(5, c).value for c in range(4, 8)] == [3, 1, 2, 1]
    assert not list(tmp_path.glob("[0-9]*/*/*"))


@pytest.mark.parametrize("failure", ["render", "save"])
@pytest.mark.parametrize("similarity", [None, "conservative"])
async def test_failure_releases_credit_and_sends_one_safe_error(
    tmp_path, monkeypatch, failure, similarity
):
    from app.services.csv_review import service

    _, delivery, price = await prepare(tmp_path, monkeypatch)
    if failure == "render":

        def broken(*args, **kwargs):
            raise ValueError("synthetic render failure")

        monkeypatch.setattr(service, "build", broken)
    else:

        def broken(*args, **kwargs):
            raise ServiceError("storage_quota")

        monkeypatch.setattr(LocalStorage, "save", broken)
    oid = await submit(
        1, "csv_review", {**inputs(), "similarity": similarity}, price, "csv-failure"
    )
    await execute_job({"delivery": delivery}, str(await job_for(oid)))
    await deliver_failures({"delivery": delivery})
    await deliver_failures({"delivery": delivery})
    async with sessions() as db:
        assert (await db.get(Order, oid)).status == "failed"
        funds = await balance(db, 1)
        assert (funds.available, funds.reserved) == (1000, 0)
    assert not delivery.files and len(delivery.errors) == 1
    assert not list(tmp_path.glob("[0-9]*/*/*"))


async def test_delivery_retry_reuses_workbook_without_early_capture(tmp_path, monkeypatch):
    from app.services.csv_review import service

    _, delivery, price = await prepare(tmp_path, monkeypatch)
    from tests.csv_similarity_fixtures import inputs as similar_inputs

    oid = await submit(1, "csv_review", similar_inputs(), price, "csv-retry")
    jid = await job_for(oid)
    original = delivery.send

    async def offline(*args):
        raise ConnectionError("synthetic delivery failure")

    monkeypatch.setattr(delivery, "send", offline)
    await execute_job({"delivery": delivery}, str(jid))
    async with sessions.begin() as db:
        assert (await db.get(Order, oid)).result
        assert (await balance(db, 1)).reserved == price
        (await db.get(Job, jid)).next_run_at = datetime.now(UTC)

    def no_build(*args, **kwargs):
        raise AssertionError("retry must use prepared XLSX")

    monkeypatch.setattr(service, "build", no_build)
    monkeypatch.setattr(delivery, "send", original)
    await execute_job({"delivery": delivery}, str(jid))
    async with sessions() as db:
        assert (await db.get(Order, oid)).status == "completed"
        assert (await balance(db, 1)).reserved == 0
    assert len(delivery.files) == 1
    assert "Similarities" in load_workbook(BytesIO(delivery.files[0][1])).sheetnames
    assert "Columns" in load_workbook(BytesIO(delivery.files[0][1])).sheetnames
    assert not list(tmp_path.glob("[0-9]*/*/*"))


async def test_bad_csv_never_creates_order_or_reserves(tmp_path, monkeypatch):
    _, _, price = await prepare(tmp_path, monkeypatch)
    with pytest.raises(ServiceError, match="input_invalid"):
        await submit(1, "csv_review", {**inputs(), "text": "A,B\n1"}, price, "csv-invalid")
    async with sessions() as db:
        assert await db.scalar(select(func.count(Order.id))) == 0
        assert (await balance(db, 1)).reserved == 0


@pytest.mark.parametrize("language", ["ar", "en"])
async def test_similarity_delivers_candidates_without_ai_and_captures_once(
    tmp_path, monkeypatch, language
):
    from tests.csv_similarity_fixtures import inputs as similar_inputs

    _, delivery, price = await prepare(tmp_path, monkeypatch)
    oid = await submit(1, "csv_review", similar_inputs(language), price, "csv-similarity")
    jid = await job_for(oid)
    await execute_job({"delivery": delivery}, str(jid))
    await execute_job({"delivery": delivery}, str(jid))
    assert len(delivery.files) == 1
    book = load_workbook(BytesIO(delivery.files[0][1]))
    assert book["Similarities"]["A4"].value == 1 and book["Similarities"]["B4"].value == 2
    assert book["Data"]["A4"].value == "00123" and book["Data"]["C4"].data_type == "s"
    assert book["Data"].max_row == 8
    assert "Columns" in book.sheetnames
    async with sessions() as db:
        assert (await db.get(Order, oid)).status == "completed"
        funds = await balance(db, 1)
        assert (funds.available, funds.reserved) == (1000 - price, 0)
        assert await db.scalar(select(func.count(CostUsage.id))) == 0
    assert not list(tmp_path.glob("[0-9]*/*/*"))


async def test_similarity_admission_limit_never_reserves(tmp_path, monkeypatch):
    from tests.csv_similarity_fixtures import inputs as similar_inputs

    _, _, price = await prepare(tmp_path, monkeypatch)
    with pytest.raises(ServiceError, match="input_invalid"):
        await submit(
            1,
            "csv_review",
            {**similar_inputs(), "text": "Name\n" + "Name\n" * 201},
            price,
            "csv-large",
        )
    async with sessions() as db:
        assert await db.scalar(select(func.count(Order.id))) == 0
        assert (await balance(db, 1)).reserved == 0


async def test_csv_version_upgrade_preserves_admin_settings_and_releases_stale_job(
    tmp_path, monkeypatch
):
    from app.services.registry import registry

    _, delivery, _ = await prepare(tmp_path, monkeypatch)
    async with sessions.begin() as db:
        service = await db.get(Service, "csv_review")
        service.price_halala = 777
    oid = await submit(1, "csv_review", inputs(), 777, "csv-legacy")
    async with sessions.begin() as db:
        service = await db.get(Service, "csv_review")
        old = {
            **service.input_schema,
            "fields": [
                field for field in service.input_schema["fields"] if field["name"] != "similarity"
            ],
        }
        service.version, service.input_schema = "1", old
        order = await db.get(Order, oid)
        order.service_version, order.input_schema_snapshot = "1", old
    async with sessions.begin() as db:
        await registry.sync(db)
    async with sessions() as db:
        service = await db.get(Service, "csv_review")
        assert service.version == "5" and service.enabled and service.price_halala == 777
    await execute_job({"delivery": delivery}, str(await job_for(oid)))
    async with sessions() as db:
        assert (await db.get(Order, oid)).status == "cancelled"
        funds = await balance(db, 1)
        assert (funds.available, funds.reserved) == (1000, 0)
    assert not delivery.files


@pytest.mark.parametrize("cached", [False, True])
@pytest.mark.parametrize("old_version", ["2", "3", "4"])
async def test_upgrade_replays_legacy_workbook_without_rebuild(
    tmp_path, monkeypatch, cached, old_version
):
    from app.services.csv_review.service import CsvReview
    from app.services.registry import registry

    store, delivery, price = await prepare(tmp_path, monkeypatch)
    oid = await submit(1, "csv_review", inputs(), price, "v2-upgrade")
    jid = await job_for(oid)
    send = delivery.send
    if cached:

        async def offline(*args):
            raise ConnectionError("synthetic delivery failure")

        monkeypatch.setattr(delivery, "send", offline)
        await execute_job({"delivery": delivery}, str(jid))
    async with sessions.begin() as db:
        service = await db.get(Service, "csv_review")
        service.version, service.price_halala, service.price_stars = old_version, 777, 25
        order = await db.get(Order, oid)
        order.service_version = old_version
        if cached:
            legacy = deepcopy(order.result)
            artifact = legacy["artifacts"][0]
            book = load_workbook(BytesIO(store.read(artifact["key"], 1)))
            if old_version == "2":
                del book["Columns"]
            else:
                book["Columns"]._charts.clear()
            content = BytesIO()
            book.save(content)
            book.close()
            file = store.save(1, "review.xlsx", content.getvalue(), artifact["mime"])
            store.delete(artifact["key"], 1)
            legacy["artifacts"] = [file.model_dump()]
            legacy["preview"] = "Legacy CSV review"
            legacy["preview_localizations"] = {"ar": "مراجعة سابقة", "en": "Legacy CSV review"}
            order.result = legacy
        (await db.get(Job, jid)).next_run_at = datetime.now(UTC)
    async with sessions.begin() as db:
        await registry.sync(db)
        service = await db.get(Service, "csv_review")
        assert service.version == "5" and service.enabled
        assert (service.price_halala, service.price_stars) == (777, 25)

    async def forbidden(*args):
        raise AssertionError("upgrade must not regenerate or append a new sheet")

    monkeypatch.setattr(CsvReview, "run", forbidden)
    monkeypatch.setattr(delivery, "send", send)
    await execute_job({"delivery": delivery}, str(jid))
    async with sessions() as db:
        assert (await db.get(Order, oid)).status == ("completed" if cached else "cancelled")
        funds = await balance(db, 1)
        assert (funds.available, funds.reserved) == (1000 - price if cached else 1000, 0)
    assert len(delivery.files) == int(cached)
    if cached:
        workbook = load_workbook(BytesIO(delivery.files[0][1]))
        assert workbook.sheetnames == [
            "Data",
            "Source",
            "Review",
        ] + (["Columns"] if old_version != "2" else [])
        if old_version != "2":
            assert not workbook["Columns"]._charts
