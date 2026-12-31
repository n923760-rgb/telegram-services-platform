"""Mini App authentication and read-only entry-point checks."""

import hashlib
import hmac
import json
from datetime import UTC, datetime
from urllib.parse import urlencode

import httpx
import pytest

from app.api.main import app
from app.miniapp.auth import InvalidMiniAppAuth, verify_init_data

TOKEN = "12345:test-bot-token"


def signed(user_id=55, issued=1700000000, extra=None):
    values = {
        "auth_date": str(issued),
        "user": json.dumps({"id": user_id, "first_name": "Test"}, separators=(",", ":")),
        **(extra or {}),
    }
    body = "\n".join(f"{key}={values[key]}" for key in sorted(values))
    key = hmac.new(b"WebAppData", TOKEN.encode(), hashlib.sha256).digest()
    values["hash"] = hmac.new(key, body.encode(), hashlib.sha256).hexdigest()
    return urlencode(values)


def test_signed_user_fresh_and_no_client_identity_override():
    assert verify_init_data(signed(), TOKEN, now=1700000001) == 55
    assert verify_init_data(signed(999), TOKEN, now=1700000001) == 999


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "user=%7B%22id%22%3A55%7D&auth_date=1700000000",
        signed().replace("55", "56"),
        signed() + "&user=%7B%7D",
        signed() + "&hash=" + "0" * 64,
        signed(issued=1699996000),
        signed(issued=1700000040),
        signed(user_id=True),
        signed(extra={"chat_type": "group"}),
    ],
)
def test_reject_invalid_forged_expired_or_ambiguous(raw):
    with pytest.raises(InvalidMiniAppAuth):
        verify_init_data(raw, TOKEN, now=1700000000)


def test_missing_server_token_is_not_auth():
    with pytest.raises(InvalidMiniAppAuth):
        verify_init_data(signed(), "", now=1700000001)


@pytest.mark.parametrize(
    "path",
    [
        "/miniapp",
        "/miniapp/app.js",
        "/miniapp/catalog-data.js",
        "/miniapp/styles.css",
        "/miniapp/styles-base.css",
        "/miniapp/styles-screens.css",
        "/miniapp/styles-modules.css",
        "/miniapp/result-review.js",
    ],
)
async def test_ui_assets_are_available_without_silent_checkout(path):
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        resp = await client.get(path)
    assert resp.status_code == 200
    assert resp.headers["cache-control"] == "no-store"
    assert resp.headers["x-content-type-options"] == "nosniff"
    assert "Content-Security-Policy" in resp.headers if path == "/miniapp" else True


async def test_no_init_data_no_session_and_no_order_creation():
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        resp = await client.post(
            "/miniapp/api/overview", json={"init_data": "auth_date=1700000000"}
        )
    assert resp.status_code == 401
    assert resp.headers["cache-control"] == "no-store"
    assert "user" not in resp.text.lower()


def test_auth_window_uses_received_timestamp():
    now = int(datetime.now(UTC).timestamp())
    assert verify_init_data(signed(issued=now - 3500), TOKEN, now=now) == 55
    with pytest.raises(InvalidMiniAppAuth):
        verify_init_data(signed(issued=now - 3601), TOKEN, now=now)


def test_catalog_serializes_the_persisted_service_model_without_an_english_column():
    from app.core.models import Service
    from app.miniapp.api import visible_services
    from app.services.registry import registry

    plugin = registry.types["csv_review"]
    row = Service(
        slug="csv_review",
        name_ar=plugin.name_ar,
        name_en=plugin.name_en,
        description_ar="وصف محفوظ",
        price_halala=300,
        price_stars=8,
        enabled=True,
    )
    for stars, price in ((False, "3.00"), (True, 8)):
        result = visible_services([row], user_id=11, stars=stars, ai_available=False)
        assert len(result) == 1
        assert result[0]["description_ar"] == result[0]["description_en"] == "وصف محفوظ"
        assert result[0]["price"] == price
        assert result[0]["name_en"] == plugin.name_en


@pytest.mark.parametrize(
    "mode,stars,amount", [("test_credit", None, "3.75"), ("stars", 9, 9), ("future", None, None)]
)
def test_order_summary_uses_historical_payment_and_never_returns_private_payload(
    mode, stars, amount
):
    from uuid import uuid4

    from app.core.models import Order, Service
    from app.miniapp.api import order_summary

    row = Order(
        id=uuid4(),
        status="future_status",
        payment_mode=mode,
        price_halala=375,
        price_stars=stars,
        inputs={"text": "private content"},
        result={"files": [{"key": "private/storage/key"}]},
        terms_snapshot={"private": True},
    )
    service = Service(name_ar="خدمة", name_en="Service", price_halala=9900)
    result = order_summary(row, service)
    assert result["amount"] == amount and result["payment_mode"] == mode
    assert result["status"] == "unknown"
    assert not {"inputs", "result", "terms_snapshot", "id", "user_id"} & result.keys()
    assert "private" not in str(result)


@pytest.mark.parametrize("ai_available", [False, True])
@pytest.mark.parametrize("username", ["", "ExampleBot"])
def test_request_links_are_configured_registry_routes_not_checkout(
    monkeypatch, ai_available, username
):
    from app.core.models import Service
    from app.core.settings import config
    from app.miniapp.api import visible_services
    from app.services.registry import registry

    monkeypatch.setattr(config(), "miniapp_bot_username", username)
    rows = [
        Service(slug=slug, name_ar=slug, name_en=slug, description_ar="test", price_halala=300)
        for slug in ("csv_review", "text_summary")
    ]
    result = visible_services(rows, user_id=11, stars=False, ai_available=ai_available)
    assert len(result) == 2
    for item in result:
        expected = username and (ai_available or not registry.types[item["slug"]].requires_ai)
        assert item["request_url"] == (
            f"https://t.me/{username}?start=request_{item['slug']}" if expected else None
        )


@pytest.mark.parametrize("args", [None, "other", "request_echo", "request_", "request_echo extra"])
async def test_start_filters_keep_home_and_handoff_disjoint(args):
    from aiogram import F
    from aiogram.filters import CommandStart
    from aiogram.filters.command import CommandException

    home = CommandStart(magic=~F.args.startswith("request_"))
    handoff = CommandStart(deep_link=True, magic=F.args.startswith("request_"))
    text = "/start" + (f" {args}" if args else "")
    matched = []
    for filter_ in (home, handoff):
        try:
            await filter_.parse_command(text, object())
            matched.append(True)
        except CommandException:
            matched.append(False)
    assert matched == ([False, True] if args and args.startswith("request_") else [True, False])
