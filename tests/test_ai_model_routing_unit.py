"""Shadow routing comparisons must never execute or bill provider requests."""

from decimal import Decimal
from unittest.mock import Mock

import pytest

from app.providers.ai.base import AIProvider
from app.providers.ai.routing import RouteProfile, compare_routes


@pytest.fixture(autouse=True)
def database():
    yield


TASK = "presentation.plan:v1"
SCHEMA = {"type": "object"}
TEXT = "مراجعة الطلب 00123"
PROMPT = "Preserve source facts."


def profile(name, bound, *, tasks=frozenset({TASK}), limit=10000):
    provider = Mock(spec=AIProvider)
    provider.upper_bound.return_value = bound
    return RouteProfile(name, provider, tasks, limit)


def compare(baseline, alternatives, **overrides):
    request = {
        "task_id": TASK,
        "phase": "generation",
        "operation": "text",
        "schema": SCHEMA,
        "text": TEXT,
        "prompt": PROMPT,
        **overrides,
    }
    return compare_routes(baseline, alternatives, **request)


def assert_no_execution(*profiles):
    for item in profiles:
        item.provider.extract_from_text.assert_not_called()
        item.provider.extract_from_image.assert_not_called()
        item.provider.translate.assert_not_called()
        item.provider.transcribe.assert_not_called()
        item.provider.balance_sar.assert_not_called()


def test_qualified_lower_bound_uses_same_request_and_never_calls_model():
    baseline = profile("baseline", Decimal("0.12"))
    candidate = profile("economy", Decimal("0.04"))
    result = compare(baseline, (candidate,))
    assert result.suggested_profile == "economy"
    assert result.baseline_bound_sar == Decimal("0.12")
    assert result.suggested_bound_sar == Decimal("0.04")
    assert result.bound_difference_sar == Decimal("0.08")
    assert result.reason == "qualified_lower_bound"
    for item in (baseline, candidate):
        item.provider.upper_bound.assert_called_once_with(SCHEMA, TEXT, PROMPT, [])
    assert_no_execution(baseline, candidate)


@pytest.mark.parametrize(
    "overrides",
    [
        {"phase": "review"},
        {"phase": "repair"},
        {"operation": "translation"},
        {"operation": "image", "images": [b"synthetic"]},
        {"images": [b"synthetic"]},
        {"task_id": "presentation.plan:v2"},
        {"text": "ا" * 6000},
    ],
)
def test_unqualified_routes_remain_pinned(overrides):
    baseline = profile("baseline", Decimal("0.12"))
    candidate = profile("economy", Decimal("0.01"))
    result = compare(baseline, (candidate,), **overrides)
    assert result.suggested_profile == "baseline"
    assert result.bound_difference_sar == 0
    candidate.provider.upper_bound.assert_not_called()
    assert_no_execution(baseline, candidate)


@pytest.mark.parametrize("bound", [Decimal("0.12"), Decimal("0.13")])
def test_equal_or_higher_bound_retains_baseline(bound):
    baseline = profile("baseline", Decimal("0.12"))
    assert compare(baseline, (profile("alternative", bound),)).suggested_profile == "baseline"


def test_ties_between_alternatives_are_stable():
    baseline = profile("baseline", Decimal("0.12"))
    first = profile("a", Decimal("0.04"))
    second = profile("z", Decimal("0.04"))
    assert compare(baseline, (second, first)).suggested_profile == "a"
    assert compare(baseline, (first, second)).suggested_profile == "a"


@pytest.mark.parametrize("bound", [Decimal("NaN"), Decimal("Infinity"), Decimal("-1"), 0.01])
def test_invalid_cost_estimates_are_rejected(bound):
    baseline = profile("baseline", Decimal("0.12"))
    candidate = profile("economy", bound)
    with pytest.raises(ValueError, match="invalid route cost bound"):
        compare(baseline, (candidate,))
    assert_no_execution(baseline, candidate)


def test_duplicate_profile_ids_are_rejected_before_estimation():
    baseline = profile("baseline", Decimal("0.12"))
    with pytest.raises(ValueError, match="duplicate route profile"):
        compare(baseline, (baseline,))
    baseline.provider.upper_bound.assert_not_called()


@pytest.mark.parametrize(
    "overrides", [{"phase": "other"}, {"operation": "other"}, {"task_id": ""}]
)
def test_invalid_request_rejected_before_estimation(overrides):
    baseline = profile("baseline", Decimal("0.12"))
    with pytest.raises(ValueError, match="invalid routing request"):
        compare(baseline, (), **overrides)
    baseline.provider.upper_bound.assert_not_called()


def test_utf8_payload_envelope_is_not_character_count():
    baseline = profile("baseline", Decimal("0.12"))
    candidate = profile("economy", Decimal("0.04"), limit=30)
    result = compare(baseline, (candidate,), schema={}, prompt="", text="ا" * 20)
    assert result.suggested_profile == "baseline"
    candidate.provider.upper_bound.assert_not_called()


@pytest.mark.parametrize("limit", [-1, True, 1000001])
def test_invalid_profile_envelope_rejected(limit):
    with pytest.raises(ValueError, match="invalid route profile"):
        profile("economy", Decimal("0.04"), limit=limit)
