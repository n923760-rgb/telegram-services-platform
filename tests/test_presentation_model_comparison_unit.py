"""Offline comparison must not equate synthetic fixtures with provider qualification."""

from dataclasses import replace
from decimal import Decimal

import pytest

from app.evaluations.model_comparison import ModelTrial, Trial, assess, compare
from app.evaluations.presentation_cases import CASES


@pytest.fixture(autouse=True)
def database():
    yield


BUDGET = Decimal("0.75")


def batch(fingerprint="a", cost="0.12"):
    return ModelTrial(
        configuration_fingerprint=fingerprint * 64,
        trials=tuple(Trial(case.name, case.reference(), Decimal(cost), 2) for case in CASES),
    )


def test_cheaper_complete_fixtures_only_qualify_for_further_review():
    report = compare(batch(), batch("b", "0.04"), case_budget_sar=BUDGET)
    assert report["candidate_for_further_review"]
    assert Decimal(report["reported_difference_sar"]) == Decimal("0.24")
    assert not report["production_qualified"]
    for result in (report["baseline"], report["alternative"]):
        assert result["fixture_passed"]
        assert not result["usage_evidence_verified"]
        assert not result["production_qualified"]
        assert result["semantic_review"] == result["visual_review"] == "NOT_RUN"


@pytest.mark.parametrize("cost", ["0.12", "0.20", "0.76"])
def test_no_saving_or_over_budget_cannot_be_recommended(cost):
    report = compare(batch(), batch("b", cost), case_budget_sar=BUDGET)
    assert not report["candidate_for_further_review"]


def test_cheaper_but_inaccurate_candidate_is_rejected():
    candidate = batch("b", "0.01")
    candidate.trials[0].candidate["deck"]["slides"][0]["bullets"].pop()
    report = compare(batch(), candidate, case_budget_sar=BUDGET)
    assert not report["alternative"]["fixture_passed"]
    assert not report["candidate_for_further_review"]


def test_expensive_single_case_cannot_be_hidden_by_lower_total():
    baseline = batch(cost="0.70")
    candidate = batch("b", "0.01")
    candidate = replace(
        candidate,
        trials=(replace(candidate.trials[0], cost_sar=Decimal("0.76")), *candidate.trials[1:]),
    )
    report = compare(baseline, candidate, case_budget_sar=BUDGET)
    assert Decimal(report["reported_difference_sar"]) > 0
    assert not report["candidate_for_further_review"]


@pytest.mark.parametrize("fault", ["missing", "duplicate", "unknown"])
def test_incomplete_case_sets_are_rejected(fault):
    candidate = batch()
    trials = candidate.trials
    if fault == "missing":
        trials = trials[:-1]
    elif fault == "duplicate":
        trials = (trials[0], trials[0], trials[2])
    else:
        trials = (replace(trials[0], case_id="unknown"), *trials[1:])
    with pytest.raises(ValueError):
        assess(replace(candidate, trials=trials), case_budget_sar=BUDGET)


@pytest.mark.parametrize("cost", [Decimal("NaN"), Decimal("Infinity"), Decimal("0"), -1, 0.04])
def test_invalid_reported_cost_rejected(cost):
    candidate = batch()
    trials = (replace(candidate.trials[0], cost_sar=cost), *candidate.trials[1:])
    with pytest.raises(ValueError):
        assess(replace(candidate, trials=trials), case_budget_sar=BUDGET)


@pytest.mark.parametrize("calls", [0, 6, True])
def test_invalid_call_counts_rejected(calls):
    candidate = batch()
    trials = (replace(candidate.trials[0], provider_calls=calls), *candidate.trials[1:])
    with pytest.raises(ValueError):
        assess(replace(candidate, trials=trials), case_budget_sar=BUDGET)


def test_same_configuration_cannot_be_compared_as_alternative():
    with pytest.raises(ValueError):
        compare(batch(), batch(), case_budget_sar=BUDGET)


def test_report_never_includes_candidate_payload():
    report = assess(batch(), case_budget_sar=BUDGET)
    assert "00123" not in str(report)
    assert "candidate" not in str(report)
