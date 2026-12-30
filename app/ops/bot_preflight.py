"""Read-only Telegram bot configuration preflight; never calls Telegram or DB."""

import argparse
import json
import re

from app.core.settings import config

TOKEN = re.compile(r"\d{5,}:[A-Za-z0-9_-]{20,}")


def inspect(cfg=None):
    cfg = cfg or config()
    errors, warnings = [], []
    token = cfg.bot_token.get_secret_value()
    if not token:
        errors.append("bot_token_missing")
    elif not TOKEN.fullmatch(token):
        errors.append("bot_token_invalid_format")
    if not cfg.admin_ids:
        errors.append("admin_ids_missing")
    elif any(type(admin) is not int or admin <= 0 for admin in cfg.admin_ids):
        errors.append("admin_ids_invalid")
    if cfg.app_env == "production" and cfg.telegram_api_environment == "test":
        warnings.append("production_on_telegram_test_environment")
    if cfg.miniapp_intake_enabled and not cfg.miniapp_url:
        errors.append("miniapp_url_required")
    if cfg.miniapp_url and not cfg.miniapp_intake_enabled:
        warnings.append("miniapp_url_without_intake")
    if cfg.miniapp_confirm_enabled and not cfg.miniapp_intake_enabled:
        warnings.append("miniapp_confirm_without_intake")
    if cfg.miniapp_url and not cfg.miniapp_bot_username:
        warnings.append("miniapp_bot_username_missing")
    if cfg.ai_enabled and (
        not cfg.ai_api_key.get_secret_value()
        or min(cfg.ai_input_usd_per_million, cfg.ai_output_usd_per_million) <= 0
    ):
        errors.append("ai_enabled_but_unconfigured")
    if not cfg.ai_enabled:
        warnings.append("ai_disabled")
    from app.services.registry import registry
    from app.workflows import WORKFLOWS

    if not registry.types:
        errors.append("service_registry_empty")
    return {
        "ready": not errors,
        "errors": errors,
        "warnings": warnings,
        "telegram_mode": cfg.telegram_mode,
        "telegram_api_environment": cfg.telegram_api_environment,
        "miniapp_enabled": bool(cfg.miniapp_url and cfg.miniapp_intake_enabled),
        "miniapp_username_set": bool(cfg.miniapp_bot_username),
        "ai_enabled": cfg.ai_enabled,
        "stars_enabled": cfg.stars_enabled,
        "service_count": len(registry.types),
        "workflow_count": len(WORKFLOWS),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    result = inspect()
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("Bot configuration preflight: " + ("READY" if result["ready"] else "BLOCKED"))
        if result["errors"]:
            print("Errors: " + ", ".join(result["errors"]))
        if result["warnings"]:
            print("Warnings: " + ", ".join(result["warnings"]))
        print(
            f"Services: {result['service_count']} | Workflows: {result['workflow_count']} "
            f"| Telegram mode: {result['telegram_mode']}"
        )
    return 0 if result["ready"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
