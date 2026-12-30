"""Guardrails and schema checks for the optional live AI provider smoke test."""

from decimal import Decimal
from types import SimpleNamespace

import pytest

from app.ops import ai_smoke
from app.providers.ai.base import AIResponse, Usage


def cfg(**overrides):
    values = {
        "ai_enabled": True,
        "ai_provider": "opencode_go",
        "ai_model": "deepseek-v4.1-flash",
        "ai_base_url": "https://opencode.ai/zen/go/v1",
        "ai_api_key": SimpleNamespace(get_secret_value=lambda: "test-key"),
        "ai_input_usd_per_million": Decimal("0.1"),
        "ai_output_usd_per_million": Decimal("0.2"),
        "usd_to_sar": Decimal("3.75"),
        "max_job_cost_sar": Decimal("2"),
        "max_file_bytes": 10 * 1024 * 1024,
    }
    values.update(overrides)
    return SimpleNamespace(**values)


class FakeProvider:
    def __init__(self, content='{"ok": true, "echo": "ok"}', bound=Decimal("0.01")):
        self.content = content
        self.bound = bound
        self.calls = []

    def upper_bound(self, schema, text, prompt, images):
        return self.bound

    async def extract_from_text(self, schema, text, prompt):
        self.calls.append("text")
        return AIResponse(self.content, Usage(10, 5, Decimal("0.001")))

    async def extract_from_image(self, schema, text, prompt, images):
        self.calls.append(("image", len(images)))
        return AIResponse(self.content, Usage(12, 4, Decimal("0.002")))


def test_guards_require_enabled_key_rates_and_https():
    assert ai_smoke.guards(cfg()) == []
    disabled = cfg(ai_enabled=False)
    assert "ai_disabled" in ai_smoke.guards(disabled)
    no_key = cfg(ai_api_key=SimpleNamespace(get_secret_value=lambda: ""))
    assert "missing_ai_api_key" in ai_smoke.guards(no_key)
    zero = cfg(ai_input_usd_per_million=Decimal("0"))
    assert "missing_positive_provider_rates" in ai_smoke.guards(zero)
    http = cfg(ai_base_url="http://example.invalid/v1")
    assert "non_https_ai_endpoint" in ai_smoke.guards(http)


async def test_text_smoke_validates_json_and_reports_usage():
    provider = FakeProvider()
    result = await ai_smoke.run_smoke(cfg(), provider)
    assert provider.calls == ["text"]
    assert result["ok"] is True and result["image_tested"] is False
    assert result["input_tokens"] == 10 and result["output_tokens"] == 5
    assert result["reported_cost_sar"] == "0.001"
    assert result["host"] == "opencode.ai"


async def test_image_smoke_passes_image_bytes_and_rejects_bad_json():
    provider = FakeProvider()
    result = await ai_smoke.run_smoke(cfg(), provider, image_bytes=b"png")
    assert provider.calls == [("image", 1)] and result["image_tested"] is True
    with pytest.raises(ai_smoke.SmokeError, match="invalid_json_response"):
        await ai_smoke.run_smoke(cfg(), FakeProvider(content="{bad"))
    with pytest.raises(ai_smoke.SmokeError, match="json_schema_mismatch"):
        await ai_smoke.run_smoke(cfg(), FakeProvider(content='{"ok": false, "echo": "ok"}'))


async def test_smoke_refuses_when_upper_bound_exceeds_job_budget():
    with pytest.raises(ai_smoke.SmokeError, match="budget_bound_exceeded"):
        await ai_smoke.run_smoke(cfg(), FakeProvider(bound=Decimal("2.01")))


async def test_smoke_wraps_budget_check_failure_without_calling_provider():
    class BrokenBound(FakeProvider):
        def upper_bound(self, schema, text, prompt, images):
            raise RuntimeError("bad pricing")

    provider = BrokenBound()
    with pytest.raises(ai_smoke.SmokeError, match="provider_budget_check_failed"):
        await ai_smoke.run_smoke(cfg(), provider)
    assert provider.calls == []


def test_cli_reports_unreadable_image_without_traceback(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(ai_smoke, "config", lambda: cfg())
    assert ai_smoke.main(["--confirm-live", "--image", str(tmp_path / "missing.png")]) == 2
    assert "Cannot read image file" in capsys.readouterr().out


def test_cli_accepts_short_flags_for_mobile_keyboards(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(ai_smoke, "config", lambda: cfg())
    assert ai_smoke.main(["-c", "-i", str(tmp_path / "missing.png"), "-j"]) == 2
    assert "Cannot read image file" in capsys.readouterr().out


def test_cli_requires_explicit_confirmation_before_any_provider_call(monkeypatch, capsys):
    def forbidden(*args, **kwargs):
        raise AssertionError("must not read provider config before confirmation")

    monkeypatch.setattr(ai_smoke, "config", forbidden)
    assert ai_smoke.main([]) == 2
    assert "confirm-live" in capsys.readouterr().out
