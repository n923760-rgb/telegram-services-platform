"""Compare archived synthetic presentation trials, never authorize model routing."""

import re
from dataclasses import dataclass
from decimal import Decimal

from app.evaluations.presentation import evaluate_plan
from app.evaluations.presentation_cases import CASES

FINGERPRINT = re.compile(r"[0-9a-f]{64}")


@dataclass(frozen=True)
class Trial:
    case_id: str
    candidate: dict
    cost_sar: Decimal
    provider_calls: int


@dataclass(frozen=True)
class ModelTrial:
    configuration_fingerprint: str
    trials: tuple[Trial, ...]


def assess(batch: ModelTrial, *, case_budget_sar: Decimal) -> dict:
    """Recompute fixture results; do not trust reported quality scores."""
    if (
        not isinstance(case_budget_sar, Decimal)
        or not case_budget_sar.is_finite()
        or case_budget_sar <= 0
        or not isinstance(batch, ModelTrial)
        or not isinstance(batch.configuration_fingerprint, str)
        or not FINGERPRINT.fullmatch(batch.configuration_fingerprint)
        or type(batch.trials) is not tuple
        or len(batch.trials) != len(CASES)
        or any(not isinstance(item, Trial) for item in batch.trials)
    ):
        raise ValueError("invalid benchmark batch")
    ids = [item.case_id for item in batch.trials]
    if any(not isinstance(name, str) for name in ids) or set(ids) != {case.name for case in CASES}:
        raise ValueError("incomplete or duplicate benchmark cases")
    trials = {item.case_id: item for item in batch.trials}
    results = []
    total = Decimal("0")
    for case in CASES:
        trial = trials[case.name]
        if (
            not isinstance(trial.candidate, dict)
            or not isinstance(trial.cost_sar, Decimal)
            or not trial.cost_sar.is_finite()
            or trial.cost_sar <= 0
            or type(trial.provider_calls) is not int
            or not 1 <= trial.provider_calls <= 5
        ):
            raise ValueError("invalid archived trial")
        score = evaluate_plan(case, trial.candidate)
        within_budget = trial.cost_sar <= case_budget_sar
        results.append(
            {
                "case": case.name,
                "fixture_passed": score["automated_passed"],
                "within_budget": within_budget,
                "cost_sar": str(trial.cost_sar),
                "provider_calls": trial.provider_calls,
            }
        )
        total += trial.cost_sar
    return {
        "configuration_fingerprint": batch.configuration_fingerprint,
        "dataset": "presentation-v1",
        "cases": results,
        "total_reported_cost_sar": str(total),
        "fixture_passed": all(row["fixture_passed"] and row["within_budget"] for row in results),
        "usage_evidence_verified": False,
        "semantic_review": "NOT_RUN",
        "visual_review": "NOT_RUN",
        "production_qualified": False,
    }


def compare(baseline: ModelTrial, alternative: ModelTrial, *, case_budget_sar: Decimal) -> dict:
    """A cheaper report is useful only when both complete fixture batches pass."""
    original = assess(baseline, case_budget_sar=case_budget_sar)
    candidate = assess(alternative, case_budget_sar=case_budget_sar)
    if original["configuration_fingerprint"] == candidate["configuration_fingerprint"]:
        raise ValueError("benchmark configurations must differ")
    difference = Decimal(original["total_reported_cost_sar"]) - Decimal(
        candidate["total_reported_cost_sar"]
    )
    return {
        "baseline": original,
        "alternative": candidate,
        "reported_difference_sar": str(difference),
        "candidate_for_further_review": (
            original["fixture_passed"] and candidate["fixture_passed"] and difference > 0
        ),
        "production_qualified": False,
    }
