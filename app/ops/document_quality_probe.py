"""Unified synthetic quality qualification, never a customer delivery gate."""

import asyncio
import json

from app.ops import document_visual_probe, pdf_text_probe, presentation_visual_probe

CHECKS = (
    "presentation_native_and_geometry",
    "presentation_text_fit",
    "presentation_design",
    "chart_source",
    "document_visual",
    "pdf_text_layer",
    "word_content",
    "human_review",
    "device_review",
    "provider_review",
)
STATUSES = frozenset({"PASS", "FAIL", "NOT_RUN"})


def summarize(checks: dict[str, str]) -> dict:
    if set(checks) - set(CHECKS) or any(value not in STATUSES for value in checks.values()):
        raise ValueError("invalid quality check")
    results = {name: checks.get(name, "NOT_RUN") for name in CHECKS}
    status = (
        "FAIL"
        if "FAIL" in results.values()
        else "NOT_RUN"
        if "NOT_RUN" in results.values()
        else "PASS"
    )
    return {
        "status": status,
        "checks": results,
        "production_delivery_enabled": False,
        "scope": "synthetic_operator_only",
    }


def _status(passed):
    return "PASS" if passed is True else "FAIL"


def _theme_check(themes, name):
    return (
        bool(themes)
        and set(themes) == {"general", "business", "editorial"}
        and all(item[name]["passed"] is True for item in themes.values())
    )


async def probe() -> dict:
    checks = {}
    errors = []
    try:
        report = await presentation_visual_probe.probe()
        checks.update(
            presentation_native_and_geometry=_status(report["passed"]),
            presentation_text_fit=_status(report["estimated_text_fit_passed"]),
            presentation_design=_status(_theme_check(report["themes"], "design_quality")),
            chart_source=_status(_theme_check(report["themes"], "chart_source")),
        )
    except Exception:
        # Do not leak document content or underlying exception messages.
        checks.update(
            presentation_native_and_geometry="FAIL",
            presentation_text_fit="FAIL",
            presentation_design="FAIL",
            chart_source="FAIL",
        )
        errors.append("presentation_probe_error")
    for name, run in (
        ("document_visual", document_visual_probe.probe),
        ("pdf_text_layer", pdf_text_probe.probe),
    ):
        try:
            report = await run()
            checks[name] = _status(report["passed"])
            if name == "document_visual":
                checks["word_content"] = _status(report["word_content"]["passed"])
        except Exception:
            checks[name] = "FAIL"
            if name == "document_visual":
                checks["word_content"] = "FAIL"
            errors.append(name + "_probe_error")
    result = summarize(checks)
    result["probe_errors"] = errors
    return result


def main() -> int:
    report = asyncio.run(probe())
    print(json.dumps(report, sort_keys=True))
    return {"PASS": 0, "FAIL": 1, "NOT_RUN": 2}[report["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
