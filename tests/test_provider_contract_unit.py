import json
from decimal import Decimal

import httpx
import pytest
from pydantic import ValidationError

from app.core.settings import Config
from app.providers.ai.openai_compatible import OpenAICompatible, ProviderRequestFailure
from app.services.base import ServiceError


def configuration(url, field="auto"):
    return Config(
        _env_file=None,
        ai_enabled=True,
        ai_api_key="test-only-not-a-secret",
        ai_base_url=url,
        ai_token_limit_parameter=field,
        ai_input_usd_per_million=Decimal("1"),
        ai_output_usd_per_million=Decimal("1"),
    )


@pytest.mark.parametrize(
    ("url", "selected", "expected"),
    [
        ("https://api.deepseek.com", "auto", "max_tokens"),
        ("https://api.deepseek.com/v1", "auto", "max_tokens"),
        ("https://API.DEEPSEEK.COM/beta", "auto", "max_tokens"),
        ("https://api.openai.com/v1", "auto", "max_completion_tokens"),
        ("https://proxy.example/v1", "auto", "max_completion_tokens"),
        ("https://api.deepseek.com.proxy.example/v1", "auto", "max_completion_tokens"),
        ("https://proxy.example/v1", "max_tokens", "max_tokens"),
        ("https://api.deepseek.com", "max_completion_tokens", "max_completion_tokens"),
    ],
)
@pytest.mark.parametrize("operation", ["text", "image", "translate"])
async def test_wire_output_limit_matches_contract(url, selected, expected, operation):
    requests = []

    def transport(request):
        requests.append(json.loads(request.content))
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": "{}"}}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 20},
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(transport)) as client:
        provider = OpenAICompatible(client)
        provider.cfg = configuration(url, selected)
        if operation == "text":
            await provider.extract_from_text({}, "source", "extract")
        elif operation == "image":
            await provider.extract_from_image({}, "source", "extract", [b"test-image"])
        else:
            await provider.translate({}, "source", "ar", "formal")
    body = requests[0]
    assert body[expected] == provider.max_output_tokens == 8192
    assert {"max_tokens", "max_completion_tokens"}.intersection(body) == {expected}
    assert "thinking" not in body and "reasoning_effort" not in body
    assert provider.upper_bound({}, "", "", []) >= provider.cost(0, body[expected])


def test_compact_wire_schema_preserves_unicode_descriptions_and_conservative_bound():
    provider = OpenAICompatible()
    provider.cfg = configuration("https://api.deepseek.com")
    schema = {
        "type": "object",
        "properties": {"name": {"type": "string", "description": "الاسم الكامل"}},
    }
    source, task = "المصدر  00123", "Keep exact source values."
    body = provider.request_body(schema, source, task, [])
    embedded = body["messages"][0]["content"].split("\nJSON schema: ", 1)[1]
    assert json.loads(embedded) == schema and "الاسم الكامل" in embedded
    assert len(embedded.encode()) < len(json.dumps(schema, ensure_ascii=False).encode())
    assert body["messages"][1]["content"][0]["text"] == source
    assert provider.upper_bound(schema, source, task, []) >= provider.cost(
        len((source + body["messages"][0]["content"]).encode()), provider.max_output_tokens
    )


async def test_excess_reported_usage_is_not_clamped_or_hidden():
    # Even a vendor ignoring the corrected limit must be settled by the existing
    # gateway: record real usage, trip the bound/pause, never fabricate a lower bill.
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(
            lambda request: httpx.Response(
                200,
                json={
                    "choices": [{"message": {"content": "{}"}}],
                    "usage": {
                        "prompt_tokens": 1590,
                        "completion_tokens": 15532,
                        "completion_tokens_details": {"reasoning_tokens": 14000},
                    },
                },
            )
        )
    ) as client:
        provider = OpenAICompatible(client)
        provider.cfg = configuration("https://api.deepseek.com")
        response = await provider.extract_from_text({}, "source", "extract")
    assert response.usage.output_tokens == 15532
    assert response.usage.cost_sar == provider.cost(1590, 15532)


def test_invalid_token_parameter_is_rejected():
    with pytest.raises(ValidationError):
        configuration("https://api.deepseek.com", "arbitrary_customer_key")


@pytest.mark.parametrize("status", [400, 401, 402, 403, 429, 500, 503])
async def test_http_failure_logs_only_status_and_preserves_error(status, caplog):
    def transport(request):
        return httpx.Response(status, text="private-provider-body")

    async with httpx.AsyncClient(transport=httpx.MockTransport(transport)) as client:
        provider = OpenAICompatible(client)
        provider.cfg = configuration("https://api.deepseek.com")
        with pytest.raises(ServiceError) as error:
            await provider.extract_from_text({}, "private-source", "private-prompt")

    assert error.value.key == "provider_failed"
    assert error.value.transient == (status == 429 or status >= 500)
    assert isinstance(error.value, ProviderRequestFailure)
    assert error.value.category == "http_status" and error.value.status_code == status
    assert f"ai_provider_http_failure status={status}" in caplog.messages
    for secret in (
        "private-provider-body",
        "private-source",
        "private-prompt",
        "test-only-not-a-secret",
    ):
        assert secret not in caplog.text


async def test_http_failure_keeps_only_safe_provider_error_code():
    def transport(request):
        return httpx.Response(
            400,
            json={"error": {"code": "MissingSessionID", "message": "private-body"}},
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(transport)) as client:
        provider = OpenAICompatible(client)
        provider.cfg = configuration("https://opencode.ai/zen/go/v1")
        with pytest.raises(ProviderRequestFailure) as error:
            await provider.extract_from_text({}, "source", "prompt")
    assert error.value.reason == "MissingSessionID"
    assert "private-body" not in repr(error.value.reason)


@pytest.mark.parametrize(
    ("failure", "category"),
    [
        ("timeout", "timeout"),
        ("connect", "http_transport"),
        ("invalid_json", "response_processing"),
    ],
)
async def test_transport_failure_diagnostics_are_redacted(failure, category, caplog):
    def transport(request):
        if failure == "timeout":
            raise httpx.ReadTimeout("private-exception", request=request)
        if failure == "connect":
            raise httpx.ConnectError("private-exception", request=request)
        return httpx.Response(200, text="private-response-not-json")

    async with httpx.AsyncClient(transport=httpx.MockTransport(transport)) as client:
        provider = OpenAICompatible(client)
        provider.cfg = configuration("https://api.deepseek.com")
        with pytest.raises(ServiceError) as error:
            await provider.extract_from_text({}, "private-source", "private-prompt")

    assert error.value.key == "provider_failed"
    assert error.value.transient is True
    assert isinstance(error.value, ProviderRequestFailure)
    assert error.value.category == category and error.value.status_code is None
    assert f"ai_provider_transport_failure category={category}" in caplog.messages
    for secret in (
        "private-exception",
        "private-response-not-json",
        "private-source",
        "private-prompt",
    ):
        assert secret not in caplog.text
