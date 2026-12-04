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
    elapsed_ms: int | None = None
    failed_calls: int | None = None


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
            or (
                trial.elapsed_ms is not None
                and (type(trial.elapsed_ms) is not int or not 1 <= trial.elapsed_ms <= 3600000)
            )
            or (
                trial.failed_calls is not None
                and (
                    type(trial.failed_calls) is not int
                    or not 0 <= trial.failed_calls <= trial.provider_calls
                )
            )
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
                "elapsed_ms": trial.elapsed_ms,
                "failed_calls": trial.failed_calls,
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


def compare_operational(
    baseline: ModelTrial, alternative: ModelTrial, *, case_budget_sar: Decimal
) -> dict:
    """Compare paired archive metrics, not live timings or verified billing.

    The stricter operational review is separate from the existing fixture
    recommendation. Missing measurements never count as zero or a pass.
    """
    report = compare(baseline, alternative, case_budget_sar=case_budget_sar)
    cases = []
    incomplete = False
    regression = False
    for original, candidate in zip(
        report["baseline"]["cases"], report["alternative"]["cases"], strict=True
    ):
        codes = []
        if not original["fixture_passed"] or not original["within_budget"]:
            codes.append("baseline_not_qualified")
        if not candidate["fixture_passed"]:
            codes.append("fixture_quality")
        if not candidate["within_budget"]:
            codes.append("case_budget")
        if Decimal(candidate["cost_sar"]) > Decimal(original["cost_sar"]):
            codes.append("cost_increase")
        if candidate["provider_calls"] > original["provider_calls"]:
            codes.append("call_increase")
        missing = []
        for metric in ("elapsed_ms", "failed_calls"):
            if original[metric] is None or candidate[metric] is None:
                missing.append(metric)
            elif candidate[metric] > original[metric]:
                codes.append(metric + "_increase")
        incomplete |= bool(missing)
        regression |= bool(codes)
        cases.append(
            {
                "case": original["case"],
                "cost_difference_sar": str(
                    Decimal(original["cost_sar"]) - Decimal(candidate["cost_sar"])
                ),
                "call_difference": original["provider_calls"] - candidate["provider_calls"],
                "elapsed_difference_ms": (
                    original["elapsed_ms"] - candidate["elapsed_ms"]
                    if "elapsed_ms" not in missing
                    else None
                ),
                "failed_call_difference": (
                    original["failed_calls"] - candidate["failed_calls"]
                    if "failed_calls" not in missing
                    else None
                ),
                "regressions": codes,
                "missing_metrics": missing,
            }
        )
    status = "FAIL" if regression else "NOT_RUN" if incomplete else "PASS"
    return {
        **report,
        "operational_review": status,
        "operational_cases": cases,
        "candidate_for_operational_review": (
            status == "PASS" and report["candidate_for_further_review"]
        ),
        "timing_evidence_verified": False,
        "failure_evidence_verified": False,
    }
