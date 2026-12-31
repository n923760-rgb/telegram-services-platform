"""Read-only Telegram Mini App foundation; never creates orders or accepts money."""

import secrets
from pathlib import Path

from fastapi import APIRouter, HTTPException, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.bot.availability import ai_admission_available
from app.core.db import sessions
from app.core.i18n import tr
from app.core.models import Order, Service, User
from app.core.settings import config
from app.miniapp.auth import InvalidMiniAppAuth, verify_init_data
from app.orders.state import ALLOWED
from app.services.catalog import CATEGORY_KEYS, ordered
from app.services.registry import registry
from app.wallet.ledger import balance, sar
from app.workflows import group_workflows

router = APIRouter()
ASSETS = Path(__file__).resolve().parent
ACTIVE_ORDER_STATES = frozenset(
    {"awaiting_payment", "waiting_confirmation", "queued", "processing", "delivering"}
)
ORDER_WINDOW = 8

CSP = (
    "default-src 'none'; script-src 'self' https://telegram.org; "
    "style-src 'self'; connect-src 'self'; img-src 'self' data:; "
    "base-uri 'none'; form-action 'none'; object-src 'none'; frame-src 'self'"
)
STATIC_HEADERS = {
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
}


class OverviewRequest(BaseModel):
    init_data: str = Field(min_length=1, max_length=8192)


@router.get("/miniapp")
async def miniapp_page():
    if config().publications_enabled:
        # A per-response style nonce also authorizes the native preview's style
        # under the inherited srcdoc policy. Script policy stays unchanged.
        nonce = secrets.token_urlsafe(24)
        content = (
            (ASSETS / "index.html")
            .read_text()
            .replace("<head>", f'<head><meta name="publication-style-nonce" content="{nonce}">', 1)
        )
        policy = CSP.replace("style-src 'self';", f"style-src 'self' 'nonce-{nonce}';")
        return Response(
            content,
            media_type="text/html",
            headers={**STATIC_HEADERS, "Content-Security-Policy": policy},
        )
    return FileResponse(
        ASSETS / "index.html",
        media_type="text/html; charset=utf-8",
        headers={**STATIC_HEADERS, "Content-Security-Policy": CSP},
    )


@router.get("/miniapp/app.js")
async def miniapp_script():
    return FileResponse(
        ASSETS / "app.js", media_type="application/javascript", headers=STATIC_HEADERS
    )


@router.get("/miniapp/styles.css")
async def miniapp_styles():
    return FileResponse(ASSETS / "styles.css", media_type="text/css", headers=STATIC_HEADERS)


@router.get("/miniapp/styles-base.css")
async def miniapp_styles_base():
    return FileResponse(ASSETS / "styles-base.css", media_type="text/css", headers=STATIC_HEADERS)


@router.get("/miniapp/styles-screens.css")
async def miniapp_styles_screens():
    return FileResponse(
        ASSETS / "styles-screens.css", media_type="text/css", headers=STATIC_HEADERS
    )


@router.get("/miniapp/styles-modules.css")
async def miniapp_styles_modules():
    return FileResponse(
        ASSETS / "styles-modules.css", media_type="text/css", headers=STATIC_HEADERS
    )


@router.get("/miniapp/catalog-data.js")
async def miniapp_catalog_data_script():
    return FileResponse(
        ASSETS / "catalog-data.js", media_type="application/javascript", headers=STATIC_HEADERS
    )


@router.get("/miniapp/intake.js")
async def miniapp_intake_script():
    return FileResponse(
        ASSETS / "intake.js", media_type="application/javascript", headers=STATIC_HEADERS
    )


@router.get("/miniapp/result-review.js")
async def miniapp_result_review_script():
    return FileResponse(
        ASSETS / "result-review.js", media_type="application/javascript", headers=STATIC_HEADERS
    )


@router.get("/miniapp/publications.js")
async def publications_script():
    return FileResponse(
        ASSETS / "publications.js", media_type="application/javascript", headers=STATIC_HEADERS
    )


def input_overview(plugin):
    """Project possible intake kinds from the public schema, without exposing values."""
    kinds = {}
    for field in plugin.input_schema.conversation():
        kind = "options" if field.choices else field.kind
        maximum = field.max_items if field.multiple else 1
        kinds[kind] = max(kinds.get(kind, 0), maximum)
    return [{"kind": kind, "max_items": maximum} for kind, maximum in kinds.items()]


def visible_services(rows, *, user_id: int, stars: bool, ai_available: bool):
    """Reuse registry/admission presentation policy; never claim checkout is available."""
    result = []
    for service in ordered(rows, registry.types):
        if not registry.can_request(service.slug, admin=user_id in config().admin_ids):
            continue
        if stars and service.price_stars is None:
            continue
        plugin = registry.types[service.slug]
        result.append(
            {
                "slug": service.slug,
                "category": plugin.category,
                "name_ar": service.name_ar,
                "name_en": service.name_en,
                "description_ar": service.description_ar,
                # Translate the registered description only. A differing persisted
                # description has no verified English translation.
                "description_en": (
                    plugin.description_en or service.description_ar
                    if service.description_ar == plugin.description_ar
                    else service.description_ar
                ),
                "input_types": input_overview(plugin),
                "price": service.price_stars if stars else sar(service.price_halala),
                "ai_unavailable": not ai_available and plugin.requires_ai,
                "ai_options_unavailable": not ai_available and plugin.optional_ai,
                "request_url": (
                    f"https://t.me/{config().miniapp_bot_username}?start=request_{service.slug}"
                    if config().miniapp_bot_username and (ai_available or not plugin.requires_ai)
                    else None
                ),
            }
        )
    return result


def order_summary(order, service):
    status = order.status if order.status in ALLOWED else "unknown"
    return {
        "reference": str(order.id)[:8],
        "name_ar": service.name_ar,
        "name_en": service.name_en,
        "status": status,
        "review_id": str(order.id)
        if config().miniapp_intake_enabled
        and status == "waiting_confirmation"
        and isinstance(order.result, dict)
        and order.result.get("needs_confirmation") is True
        else None,
        "status_ar": tr(f"status_{status}", "ar"),
        "status_en": tr(f"status_{status}", "en"),
        "created_at": order.created_at.isoformat() if order.created_at else None,
        "payment_mode": order.payment_mode,
        "amount": order.price_stars
        if order.payment_mode == "stars"
        else sar(order.price_halala)
        if order.payment_mode == "test_credit"
        else None,
    }


@router.post("/miniapp/api/overview")
async def overview(payload: OverviewRequest, response: Response):
    response.headers["Cache-Control"] = "no-store"
    try:
        user_id = verify_init_data(payload.init_data, config().bot_token.get_secret_value())
    except InvalidMiniAppAuth:
        raise HTTPException(
            401, "Mini App authentication required", headers={"Cache-Control": "no-store"}
        ) from None
    async with sessions() as db:
        user = await db.get(User, user_id)
        if user and user.banned:
            raise HTTPException(403, "access denied", headers={"Cache-Control": "no-store"})
        language = user.language if user and user.language in ("ar", "en") else "ar"
        stars = config().stars_enabled
        services = (
            await db.scalars(
                select(Service).where(Service.enabled.is_(True)).order_by(Service.slug)
            )
        ).all()
        ai_available = await ai_admission_available(db)
        # Reserve a separate bounded window for active work, so newer finished
        # orders cannot hide an older request waiting for customer action.
        membership = Order.status.in_(ACTIVE_ORDER_STATES)
        owned_ids = (
            select(Order.id)
            .where(Order.user_id == user_id)
            .order_by(Order.created_at.desc(), Order.id.desc())
            .limit(ORDER_WINDOW)
        )
        window = owned_ids.where(membership).union_all(owned_ids.where(~membership)).subquery()
        # One statement gives both windows the same database snapshot while a
        # worker is transitioning an order between active and terminal states.
        orders = (
            await db.execute(
                select(Order, Service)
                .join(Service, Service.slug == Order.service_slug)
                .where(Order.user_id == user_id, Order.id.in_(select(window.c.id)))
                .order_by(Order.created_at.desc(), Order.id.desc())
            )
        ).all()
        funds = None if stars else await balance(db, user_id)

    visible = visible_services(services, user_id=user_id, stars=stars, ai_available=ai_available)
    output = {
        "language": language,
        "intake_enabled": config().miniapp_intake_enabled,
        "publications_enabled": config().publications_enabled,
        "confirmation_enabled": config().miniapp_confirm_enabled and not config().stars_enabled,
        "payment_mode": "stars" if stars else "test_credit",
        "bot_url": f"https://t.me/{config().miniapp_bot_username}"
        if config().miniapp_bot_username
        else None,
        "orders_window": ORDER_WINDOW,
        "categories": [
            {"key": key, "ar": tr(label, "ar"), "en": tr(label, "en")}
            for key, label in CATEGORY_KEYS.items()
        ],
        "services": visible,
        "workflows": group_workflows(visible),
        "orders": [order_summary(order, service) for order, service in orders],
        "credit": None
        if funds is None
        else {
            "available_sar": sar(funds.available),
            "reserved_sar": sar(funds.reserved),
        },
    }
    return output
