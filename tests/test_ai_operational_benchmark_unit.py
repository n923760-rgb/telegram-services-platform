"""Paired operational benchmark evidence is distinct from fixture quality."""

from dataclasses import replace
from decimal import Decimal

import pytest

from app.evaluations.model_comparison import ModelTrial, Trial, assess, compare_operational
from app.evaluations.presentation_cases import CASES


@pytest.fixture(autouse=True)
def database():
    yield


BUDGET = Decimal("0.75")


def batch(fingerprint, cost, *, elapsed=2000, calls=2, failed=0):
    return ModelTrial(
        fingerprint * 64,
        tuple(
            Trial(case.name, case.reference(), Decimal(cost), calls, elapsed, failed)
            for case in CASES
        ),
    )


def change_first(model, **changes):
    return replace(model, trials=(replace(model.trials[0], **changes), *model.trials[1:]))


def compare_pair(alternative, baseline=None):
    return compare_operational(
        batch("a", "0.12") if baseline is None else baseline,
        alternative,
        case_budget_sar=BUDGET,
    )


def test_complete_non_regressing_archive_can_be_reviewed_but_not_deployed():
    result = compare_pair(batch("b", "0.04", elapsed=1000, calls=1))
    assert result["operational_review"] == "PASS"
    assert result["candidate_for_operational_review"]
    assert not result["production_qualified"]
    assert not result["timing_evidence_verified"]
    assert not result["failure_evidence_verified"]
    for case in result["operational_cases"]:
        assert case["cost_difference_sar"] == "0.08"
        assert case["call_difference"] == 1
        assert case["elapsed_difference_ms"] == 1000
        assert case["failed_call_difference"] == 0
        assert not case["regressions"] and not case["missing_metrics"]


@pytest.mark.parametrize(
    ("change", "code"),
    [
        ({"cost_sar": Decimal("0.13")}, "cost_increase"),
        ({"provider_calls": 3}, "call_increase"),
        ({"elapsed_ms": 2001}, "elapsed_ms_increase"),
        ({"failed_calls": 1}, "failed_calls_increase"),
    ],
)
def test_one_case_regression_cannot_be_hidden_by_aggregate_savings(change, code):
    result = compare_pair(change_first(batch("b", "0.04", elapsed=1000), **change))
    assert result["candidate_for_further_review"]
    assert result["operational_review"] == "FAIL"
    assert not result["candidate_for_operational_review"]
    assert code in result["operational_cases"][0]["regressions"]


@pytest.mark.parametrize("metric", ["elapsed_ms", "failed_calls"])
def test_absent_measurement_is_not_zero_or_success(metric):
    result = compare_pair(change_first(batch("b", "0.04"), **{metric: None}))
    assert result["operational_review"] == "NOT_RUN"
    assert not result["candidate_for_operational_review"]
    assert result["operational_cases"][0]["missing_metrics"] == [metric]


def test_failure_takes_precedence_over_missing_measurement():
    alternative = change_first(batch("b", "0.04"), elapsed_ms=None, failed_calls=1)
    result = compare_pair(alternative)
    assert result["operational_review"] == "FAIL"


@pytest.mark.parametrize(
    "changes",
    [
        {"elapsed_ms": True},
        {"elapsed_ms": 0},
        {"elapsed_ms": 3600001},
        {"failed_calls": True},
        {"failed_calls": -1},
        {"failed_calls": 3},
    ],
)
def test_invalid_operational_measurements_rejected(changes):
    with pytest.raises(ValueError, match="invalid archived trial"):
        assess(change_first(batch("a", "0.12"), **changes), case_budget_sar=BUDGET)


def test_inaccurate_baseline_cannot_pass_operational_review():
    original = batch("a", "0.12")
    original.trials[0].candidate["deck"]["slides"][0]["bullets"].pop()
    result = compare_pair(batch("b", "0.04"), baseline=original)
    assert result["operational_review"] == "FAIL"
    assert "baseline_not_qualified" in result["operational_cases"][0]["regressions"]


def test_equal_cost_does_not_create_new_route_recommendation():
    result = compare_pair(batch("b", "0.12"))
    assert result["operational_review"] == "PASS"
    assert not result["candidate_for_operational_review"]
