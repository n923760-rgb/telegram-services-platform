"""Read-only Telegram bot configuration preflight checks."""

from app.core.settings import Config
from app.ops.bot_preflight import inspect

TOKEN = "123456:AAAAAAAAAAAAAAAAAAAAAAAA"


def make(**overrides):
    values = {
        "_env_file": None,
        "bot_token": TOKEN,
        "admin_ids": [12345],
        "ai_enabled": False,
        "miniapp_url": "",
        "miniapp_intake_enabled": False,
    }
    values.update(overrides)
    return Config(**values)


def test_ready_configuration_reports_actionable_warnings_without_secrets():
    result = inspect(make())
    assert result["ready"] is True
    assert result["errors"] == []
    assert "ai_disabled" in result["warnings"]
    assert TOKEN not in str(result)


def test_token_admin_and_miniapp_coherence_errors():
    assert "bot_token_missing" in inspect(make(bot_token=""))["errors"]
    assert "bot_token_invalid_format" in inspect(make(bot_token="not-a-token"))["errors"]
    assert "admin_ids_missing" in inspect(make(admin_ids=[]))["errors"]
    result = inspect(make(miniapp_intake_enabled=True, miniapp_url=""))
    assert "miniapp_url_required" in result["errors"]
    result = inspect(make(miniapp_url="https://mini.example/miniapp", miniapp_intake_enabled=False))
    assert "miniapp_url_without_intake" in result["warnings"]
    result = inspect(
        make(
            miniapp_intake_enabled=False,
            miniapp_confirm_enabled=True,
        )
    )
    assert "miniapp_confirm_without_intake" in result["warnings"]


def test_enabled_ai_requires_key_and_positive_rates():
    from pydantic import SecretStr

    cfg = make(
        ai_enabled=True,
        ai_api_key="valid-key",
        ai_input_usd_per_million="0.1",
        ai_output_usd_per_million="0.2",
    )
    cfg.ai_api_key = SecretStr("")
    assert "ai_enabled_but_unconfigured" in inspect(cfg)["errors"]
