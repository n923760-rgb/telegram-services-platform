"""Mini App overview publishes workflow groups as an additive field."""

from pydantic import SecretStr
from sqlalchemy import select

from app.core.db import sessions
from app.core.models import Service
from app.core.settings import config
from tests.test_miniapp import TOKEN
from tests.test_miniapp_flow import overview_for


async def test_overview_groups_enabled_services_for_customer(monkeypatch):
    monkeypatch.setattr(config(), "bot_token", SecretStr(TOKEN))
    from app.services.registry import registry

    monkeypatch.setattr(registry.types["echo"], "admin_only", True)
    async with sessions.begin() as db:
        for slug in ("csv_review", "qr_codes", "echo"):
            service = await db.scalar(select(Service).where(Service.slug == slug))
            service.enabled = True
    response = await overview_for(11)
    assert response.status_code == 200
    groups = response.json()["workflows"]
    assert [group["slug"] for group in groups] == [
        "data_to_excel",
        "business_card",
        "digital_products",
    ]
    assert [choice["service"]["slug"] for choice in groups[0]["choices"]] == ["csv_review"]
    assert [choice["service"]["slug"] for choice in groups[1]["choices"]] == ["qr_codes"]
    assert [choice["service"]["slug"] for choice in groups[2]["choices"]] == ["qr_codes"]
    assert "echo" not in response.text
