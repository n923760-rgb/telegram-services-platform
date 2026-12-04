"""Evidence must precede cost comparison; shadow routing never enables production."""

from dataclasses import replace
from decimal import Decimal
from unittest.mock import Mock

import pytest

from app.evaluations.evidence_routing import TASK, ArchivedRoute, recommend
from app.evaluations.model_comparison import ModelTrial, Trial
from app.evaluations.presentation_cases import CASES
from app.providers.ai.base import AIProvider
from app.providers.ai.job_estimate import TextStage
from app.providers.ai.routing import RouteProfile


@pytest.fixture(autouse=True)
def database():
    yield


def route(name, fingerprint, cost, bound, *, qualified=True):
    provider = Mock(spec=AIProvider)
    provider.upper_bound.return_value = Decimal(bound)
    profile = RouteProfile(name, provider, frozenset({TASK}) if qualified else frozenset(), 10000)
    trial = ModelTrial(
        fingerprint * 64,
        tuple(Trial(case.name, case.reference(), Decimal(cost), 2) for case in CASES),
    )
    return ArchivedRoute(profile, fingerprint * 64, trial)


def baseline():
    return route("baseline", "a", "0.12", "0.12")


def candidate(**kwargs):
    return route("economy", "b", "0.04", "0.04", **kwargs)


def run(original, alternatives, *, budget="0.30"):
    return recommend(
        original,
        alternatives,
        stages=tuple(
            TextStage(phase, {"type": "object"}, "الطلب 00123", "Preserve facts")
            for phase in ("generation", "repair", "review")
        ),
        budget_sar=Decimal(budget),
        case_budget_sar=Decimal("0.75"),
    )


def test_complete_evidence_and_cost_allow_only_further_review():
    original, economy = baseline(), candidate()
    result = run(original, (economy,))
    assert result["candidate_profile"] == "economy"
    assert result["candidate_bound_sar"] == "0.28"
    assert result["candidate_for_further_review"]
    assert not result["production_qualified"]
    assert not result["configuration_binding_verified"]
    assert not result["usage_evidence_verified"]
    assert "00123" not in str(result)
    economy.profile.provider.extract_from_text.assert_not_called()
    original.profile.provider.extract_from_text.assert_not_called()


def test_unqualified_task_is_not_compared_for_cost():
    economy = candidate(qualified=False)
    result = run(baseline(), (economy,))
    assert result["candidate_profile"] == "baseline"
    assert result["evidence"]["economy"] == "task_not_qualified"
    economy.profile.provider.upper_bound.assert_not_called()


def test_inaccurate_archive_blocks_cheaper_route():
    economy = candidate()
    economy.trial.trials[0].candidate["deck"]["slides"][0]["bullets"].pop()
    result = run(baseline(), (economy,))
    assert result["candidate_profile"] == "baseline"
    assert not result["candidate_for_further_review"]
    economy.profile.provider.upper_bound.assert_not_called()


def test_reported_cost_without_bound_saving_does_not_win():
    economy = route("economy", "b", "0.04", "0.13")
    result = run(baseline(), (economy,), budget="0.40")
    assert result["candidate_profile"] == "baseline"
    assert not result["candidate_for_further_review"]


def test_full_job_over_budget_blocks_further_review():
    result = run(baseline(), (candidate(),), budget="0.20")
    assert result["candidate_profile"] == "economy"
    assert not result["within_budget"]
    assert not result["candidate_for_further_review"]


def test_mismatched_archive_fingerprint_is_rejected():
    with pytest.raises(ValueError, match="invalid archived route binding"):
        replace(candidate(), configuration_fingerprint="c" * 64)


def test_duplicate_configuration_is_rejected():
    original = baseline()
    other = route("other", "a", "0.04", "0.04")
    with pytest.raises(ValueError, match="duplicate archived route"):
        run(original, (other,))


def test_no_alternatives_keeps_baseline():
    result = run(baseline(), (), budget="0.40")
    assert result["baseline_fixture_passed"]
    assert result["candidate_profile"] == "baseline"
    assert not result["candidate_for_further_review"]
