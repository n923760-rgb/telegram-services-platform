"""Quality summaries must not turn missing or failed checks into a pass."""

from unittest.mock import AsyncMock

import pytest

from app.ops import document_quality_probe as quality


@pytest.fixture(autouse=True)
def database():
    yield


def test_missing_checks_remain_not_run():
    result = quality.summarize({"document_visual": "PASS"})
    assert result["status"] == "NOT_RUN"
    assert result["checks"]["word_content"] == "NOT_RUN"
    assert not result["production_delivery_enabled"]


def test_failure_takes_precedence_over_missing_checks():
    assert quality.summarize({"pdf_text_layer": "FAIL"})["status"] == "FAIL"


def test_all_pass_is_not_production_authorization():
    result = quality.summarize(dict.fromkeys(quality.CHECKS, "PASS"))
    assert result["status"] == "PASS"
    assert not result["production_delivery_enabled"]


@pytest.mark.parametrize("checks", [{"unknown": "PASS"}, {"document_visual": "SKIPPED"}])
def test_invalid_status_or_check_rejected(checks):
    with pytest.raises(ValueError, match="invalid quality check"):
        quality.summarize(checks)


async def test_probe_keeps_independent_failures_and_pending_reviews(monkeypatch):
    themes = {
        name: {"design_quality": {"passed": True}, "chart_source": {"passed": True}}
        for name in ("general", "business", "editorial")
    }
    monkeypatch.setattr(
        quality.presentation_visual_probe,
        "probe",
        AsyncMock(
            return_value={"passed": True, "estimated_text_fit_passed": False, "themes": themes}
        ),
    )
    monkeypatch.setattr(
        quality.document_visual_probe,
        "probe",
        AsyncMock(return_value={"passed": True, "word_content": {"passed": True}}),
    )
    monkeypatch.setattr(quality.pdf_text_probe, "probe", AsyncMock(return_value={"passed": False}))
    result = await quality.probe()
    assert result["status"] == "FAIL"
    assert result["checks"]["presentation_text_fit"] == "FAIL"
    assert result["checks"]["presentation_design"] == "PASS"
    assert result["checks"]["chart_source"] == "PASS"
    assert result["checks"]["document_visual"] == "PASS"
    assert result["checks"]["pdf_text_layer"] == "FAIL"
    assert result["checks"]["word_content"] == "PASS"
    assert result["checks"]["human_review"] == "NOT_RUN"


async def test_probe_errors_are_redacted_and_other_checks_continue(monkeypatch):
    monkeypatch.setattr(
        quality.presentation_visual_probe,
        "probe",
        AsyncMock(side_effect=RuntimeError("synthetic private marker")),
    )
    monkeypatch.setattr(
        quality.document_visual_probe,
        "probe",
        AsyncMock(return_value={"passed": True, "word_content": {"passed": True}}),
    )
    monkeypatch.setattr(quality.pdf_text_probe, "probe", AsyncMock(return_value={"passed": True}))
    result = await quality.probe()
    assert result["status"] == "FAIL"
    assert result["probe_errors"] == ["presentation_probe_error"]
    assert result["checks"]["document_visual"] == "PASS"
    assert "synthetic private marker" not in str(result)
