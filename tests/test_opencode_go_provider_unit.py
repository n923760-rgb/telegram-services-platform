"""OpenCode Go + DeepSeek Flash preset wiring stays explicit and testable."""

from decimal import Decimal

import httpx

from app.core.settings import Config
from app.providers.ai.openai_compatible import OpenAICompatible


def make_config(**overrides):
    values = {
        "_env_file": None,
        "ai_enabled": True,
        "ai_provider": "opencode_go",
        "ai_base_url": "https://opencode.ai/zen/go/v1",
        "ai_model": "deepseek-v4.1-flash",
        "ai_api_key": "synthetic-key-only",
        "ai_input_usd_per_million": Decimal("0.10"),
        "ai_output_usd_per_million": Decimal("0.20"),
        "ai_token_limit_parameter": "auto",
    }
    values.update(overrides)
    return Config(**values)


def test_default_config_targets_opencode_go_deepseek_flash(monkeypatch):
    for name in (
        "AI_PROVIDER",
        "AI_BASE_URL",
        "AI_MODEL",
        "AI_TOKEN_LIMIT_PARAMETER",
    ):
        monkeypatch.delenv(name, raising=False)
    cfg = Config(_env_file=None)
    assert cfg.ai_provider == "opencode_go"
    assert cfg.ai_base_url == "https://opencode.ai/zen/go/v1"
    assert cfg.ai_model == "deepseek-v4.1-flash"
    assert cfg.ai_enabled is False


def test_opencode_go_uses_legacy_max_tokens_field(monkeypatch):
    cfg = make_config()
    monkeypatch.setattr("app.providers.ai.openai_compatible.config", lambda: cfg)
    adapter = OpenAICompatible()
    body = adapter.request_body({}, "اختبار", "prompt", [])
    assert body["model"] == "deepseek-v4.1-flash"
    assert body["max_tokens"] == 8192
    assert "max_completion_tokens" not in body


def test_opencode_go_alias_is_accepted_by_runtime(monkeypatch):
    from app.providers import runtime

    cfg = make_config(ai_enabled=False)
    monkeypatch.setattr(runtime, "config", lambda: cfg)
    monkeypatch.setattr(runtime, "OpenAICompatible", lambda: "adapter")
    assert runtime.provider() == "adapter"
    monkeypatch.setattr(runtime, "config", lambda: make_config(ai_provider="unknown"))
    try:
        runtime.provider()
    except ValueError:
        pass
    else:
        raise AssertionError("unknown provider must be rejected")


def test_env_example_documents_opencode_go_and_openai_compatible():
    from pathlib import Path

    env = (Path(__file__).resolve().parent.parent / ".env.example").read_text()
    assert "AI_PROVIDER=opencode_go" in env
    assert "AI_BASE_URL=https://opencode.ai/zen/go/v1" in env
    assert "AI_MODEL=deepseek-v4.1-flash" in env
    assert "openai_compatible" in env


async def test_opencode_go_sends_session_and_user_agent_headers(monkeypatch):
    cfg = make_config()
    monkeypatch.setattr("app.providers.ai.openai_compatible.config", lambda: cfg)
    seen = []

    def transport(request):
        seen.append(request)
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": "{}"}}],
                "usage": {"prompt_tokens": 1, "completion_tokens": 1},
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(transport)) as client:
        await OpenAICompatible(client).extract_from_text({}, "text", "prompt")
    assert len(seen) == 1
    assert seen[0].headers["x-opencode-session"]
    assert seen[0].headers["x-opencode-session"].count("-") == 4
    assert seen[0].headers["user-agent"] == "telegram-services-platform/1.0"
    assert seen[0].headers["authorization"].startswith("Bearer ")
