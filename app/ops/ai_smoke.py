"""One-shot AI provider qualification check; refuses to run unless explicitly enabled."""

import argparse
import asyncio
import json
import time
from urllib.parse import urlsplit

from app.core.settings import config

PROMPT = (
    "Return one JSON object only with exactly two keys: "
    '{"ok": true, "echo": "ok"}. No markdown, no extra text.'
)
TEXT = "Provider qualification ping."


class SmokeError(Exception):
    pass


def guards(cfg):
    reasons = []
    if not cfg.ai_enabled:
        reasons.append("ai_disabled")
    if not cfg.ai_api_key.get_secret_value():
        reasons.append("missing_ai_api_key")
    if min(cfg.ai_input_usd_per_million, cfg.ai_output_usd_per_million, cfg.usd_to_sar) <= 0:
        reasons.append("missing_positive_provider_rates")
    if not cfg.ai_base_url.startswith("https://"):
        reasons.append("non_https_ai_endpoint")
    return reasons


async def run_smoke(cfg, provider, image_bytes=None, timeout=90):
    schema = {
        "type": "object",
        "properties": {"ok": {"type": "boolean"}, "echo": {"type": "string"}},
        "required": ["ok", "echo"],
        "additionalProperties": False,
    }
    images = [image_bytes] if image_bytes else []
    try:
        bound = provider.upper_bound(schema, TEXT, PROMPT, images)
    except Exception as error:
        raise SmokeError("provider_budget_check_failed") from error
    if bound > cfg.max_job_cost_sar:
        raise SmokeError("budget_bound_exceeded")
    started = time.monotonic()
    try:
        if images:
            response = await asyncio.wait_for(
                provider.extract_from_image(schema, TEXT, PROMPT, images), timeout=timeout
            )
        else:
            response = await asyncio.wait_for(
                provider.extract_from_text(schema, TEXT, PROMPT), timeout=timeout
            )
    except SmokeError:
        raise
    except Exception as error:
        status = getattr(error, "status_code", None)
        reason = getattr(error, "reason", None)
        detail = "provider_call_failed"
        if status:
            detail += f" status={status}"
        if reason:
            detail += f" reason={reason}"
        raise SmokeError(detail) from error
    elapsed = (time.monotonic() - started) * 1000
    try:
        payload = json.loads(response.content)
    except (TypeError, ValueError):
        raise SmokeError("invalid_json_response") from None
    if not (
        isinstance(payload, dict)
        and payload.get("ok") is True
        and isinstance(payload.get("echo"), str)
        and payload["echo"] == "ok"
    ):
        raise SmokeError("json_schema_mismatch")
    return {
        "ok": True,
        "provider": cfg.ai_provider,
        "model": cfg.ai_model,
        "host": urlsplit(cfg.ai_base_url).hostname,
        "image_tested": bool(images),
        "latency_ms": round(elapsed, 1),
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens,
        "reported_cost_sar": str(response.usage.cost_sar),
        "upper_bound_sar": str(bound),
        "max_job_cost_sar": str(cfg.max_job_cost_sar),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-c", "--confirm-live", action="store_true")
    parser.add_argument("-i", "--image", help="Optional local image to test vision input")
    parser.add_argument("-j", "--json", action="store_true")
    args = parser.parse_args(argv)
    if not args.confirm_live:
        print(
            "Refusing live AI call: pass --confirm-live after setting ai_enabled and provider rates."
        )
        return 2
    cfg = config()
    reasons = guards(cfg)
    if reasons:
        print("AI provider is not ready: " + ", ".join(reasons))
        return 2
    image_bytes = None
    if args.image:
        from pathlib import Path

        path = Path(args.image)
        try:
            image_bytes = path.read_bytes()
        except OSError:
            print("Cannot read image file")
            return 2
        if len(image_bytes) > cfg.max_file_bytes:
            print("Image exceeds MAX_FILE_BYTES")
            return 2
    from app.providers.runtime import provider

    try:
        result = asyncio.run(run_smoke(cfg, provider(), image_bytes))
    except SmokeError as error:
        result = {"ok": False, "error": str(error)}
        print(json.dumps(result, ensure_ascii=False) if args.json else f"FAIL: {error}")
        return 1
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(
            "PASS: provider={provider} model={model} host={host} "
            "image_tested={image_tested} latency_ms={latency_ms} "
            "tokens={input_tokens}/{output_tokens} cost_sar={reported_cost_sar} "
            "upper_bound_sar={upper_bound_sar}".format(**result)
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
