"""Whole-job cost estimates include pinned repair/review; no paid calls."""

from decimal import Decimal
from unittest.mock import Mock

import pytest

from app.providers.ai.base import AIProvider
from app.providers.ai.job_estimate import TextStage, compare_job
from app.providers.ai.routing import RouteProfile


@pytest.fixture(autouse=True)
def database():
    yield


TASK = "presentation.plan:v1"


def profile(name, bound, *, qualified=True):
    provider = Mock(spec=AIProvider)
    provider.upper_bound.return_value = Decimal(bound)
    return RouteProfile(name, provider, frozenset({TASK}) if qualified else frozenset(), 10000)


def stages():
    return tuple(
        TextStage(phase, {"type": "object"}, "الطلب 00123", "Preserve facts")
        for phase in ("generation", "repair", "review")
    )


def compare(baseline, candidate, *, budget="0.30", calls=None):
    return compare_job(
        baseline,
        (candidate,),
        task_id=TASK,
        stages=stages() if calls is None else calls,
        budget_sar=Decimal(budget),
    )


def test_complete_scenario_counts_pinned_review_and_repair():
    baseline, candidate = profile("baseline", "0.12"), profile("economy", "0.04")
    result = compare(baseline, candidate)
    assert result.baseline_bound_sar == Decimal("0.36")
    assert result.suggested_bound_sar == Decimal("0.28")
    assert result.bound_difference_sar == Decimal("0.08")
    assert result.generation_profile == "economy"
    assert result.planned_calls == 3
    assert result.within_budget
    assert baseline.provider.upper_bound.call_count == 3
    assert candidate.provider.upper_bound.call_count == 1
    for item in (baseline, candidate):
        item.provider.extract_from_text.assert_not_called()
        item.provider.extract_from_image.assert_not_called()
        item.provider.translate.assert_not_called()
        item.provider.balance_sar.assert_not_called()


def test_generation_savings_do_not_hide_full_job_over_budget():
    result = compare(profile("baseline", "0.12"), profile("economy", "0.04"), budget="0.20")
    assert not result.within_budget
    assert result.reason == "scenario_over_budget"
    assert result.suggested_bound_sar == Decimal("0.28")


def test_unqualified_model_does_not_reduce_bound():
    baseline, candidate = profile("baseline", "0.12"), profile("economy", "0.01", qualified=False)
    result = compare(baseline, candidate, budget="0.36")
    assert result.generation_profile == "baseline"
    assert result.bound_difference_sar == 0
    assert result.within_budget
    candidate.provider.upper_bound.assert_not_called()


@pytest.mark.parametrize("budget", ["0", "-1", "NaN", "Infinity"])
def test_invalid_budget_rejected_before_estimation(budget):
    baseline, candidate = profile("baseline", "0.12"), profile("economy", "0.04")
    with pytest.raises(ValueError, match="invalid job cost scenario"):
        compare(baseline, candidate, budget=budget)
    baseline.provider.upper_bound.assert_not_called()


@pytest.mark.parametrize(
    "calls",
    [(), stages()[1:], stages() * 2, (stages()[0], stages()[0])],
)
def test_invalid_stage_sequence_rejected_before_estimation(calls):
    baseline, candidate = profile("baseline", "0.12"), profile("economy", "0.04")
    with pytest.raises(ValueError, match="invalid job cost scenario"):
        compare(baseline, candidate, calls=calls)
    baseline.provider.upper_bound.assert_not_called()
