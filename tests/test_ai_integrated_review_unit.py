"""Strict shadow recommendations require paired operations and native output."""

from dataclasses import replace
from decimal import Decimal
from unittest.mock import Mock

import pytest

from app.evaluations.ai_archive_native import inspect_archive_native
from app.evaluations.evidence_routing import TASK, ArchivedRoute, recommend
from app.evaluations.model_comparison import ModelTrial, Trial
from app.evaluations.presentation_cases import CASES
from app.providers.ai.base import AIProvider
from app.providers.ai.job_estimate import TextStage
from app.providers.ai.routing import RouteProfile


@pytest.fixture(autouse=True)
def database():
    yield


def route(name, fingerprint, cost, *, elapsed=1000):
    provider = Mock(spec=AIProvider)
    provider.upper_bound.return_value = Decimal(cost)
    profile = RouteProfile(name, provider, frozenset({TASK}), 10000)
    trial = ModelTrial(
        fingerprint * 64,
        tuple(Trial(case.name, case.reference(), Decimal(cost), 2, elapsed, 0) for case in CASES),
    )
    return ArchivedRoute(profile, fingerprint * 64, trial)


def compare(baseline, candidate, *, strict=True):
    return recommend(
        baseline,
        (candidate,),
        stages=(TextStage("generation", {}, "Synthetic record", "Preserve facts"),),
        budget_sar=Decimal("0.50"),
        case_budget_sar=Decimal("0.75"),
        strict_review=strict,
    )


def test_native_archive_rejects_changed_source():
    original = route("base", "a", "0.12")
    original.trial.trials[0].candidate["deck"]["slides"][0]["bullets"].pop()
    report = inspect_archive_native(original.trial)
    assert report["status"] == "FAIL"
    assert report["cases"][CASES[0].name] == "FAIL"
    assert report["rendered_review"] == "NOT_RUN"


def test_complete_strict_review_remains_offline(monkeypatch):
    baseline = route("base", "a", "0.12")
    candidate = route("economy", "b", "0.04")
    probe = Mock(return_value={"status": "PASS"})
    monkeypatch.setattr("app.evaluations.evidence_routing.inspect_archive_native", probe)
    report = compare(baseline, candidate)
    assert probe.call_count == 2
    assert report["candidate_profile"] == "economy"
    assert report["candidate_for_further_review"]
    assert not report["production_qualified"]
    assert report["human_review"] == "NOT_RUN"
    candidate.profile.provider.extract_from_text.assert_not_called()


@pytest.mark.parametrize("elapsed", [None, 1001])
def test_missing_or_regressing_timing_blocks_strict_route(elapsed, monkeypatch):
    baseline = route("base", "a", "0.12")
    candidate = route("economy", "b", "0.04", elapsed=elapsed)
    probe = Mock(return_value={"status": "PASS"})
    monkeypatch.setattr("app.evaluations.evidence_routing.inspect_archive_native", probe)
    report = compare(baseline, candidate)
    assert report["candidate_profile"] == "base"
    assert report["evidence"]["economy"] == "operational_evidence_insufficient"
    candidate.profile.provider.upper_bound.assert_not_called()


def test_native_failure_blocks_strict_route(monkeypatch):
    baseline = route("base", "a", "0.12")
    candidate = route("economy", "b", "0.04")
    probe = Mock(side_effect=[{"status": "PASS"}, {"status": "FAIL"}])
    monkeypatch.setattr("app.evaluations.evidence_routing.inspect_archive_native", probe)
    report = compare(baseline, candidate)
    assert report["candidate_profile"] == "base"
    assert report["evidence"]["economy"] == "native_quality_insufficient"
    candidate.profile.provider.upper_bound.assert_not_called()


def test_legacy_shadow_review_does_not_require_native_probe(monkeypatch):
    baseline = route("base", "a", "0.12")
    candidate = route("economy", "b", "0.04")
    candidate = replace(
        candidate,
        trial=replace(
            candidate.trial,
            trials=tuple(replace(item, elapsed_ms=None) for item in candidate.trial.trials),
        ),
    )
    probe = Mock(side_effect=AssertionError("unexpected native probe"))
    monkeypatch.setattr("app.evaluations.evidence_routing.inspect_archive_native", probe)
    assert compare(baseline, candidate, strict=False)["candidate_profile"] == "economy"
    probe.assert_not_called()
