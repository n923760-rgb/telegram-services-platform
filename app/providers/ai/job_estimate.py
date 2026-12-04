"""Offline, full-job text cost scenarios on top of qualified route comparison.

A scenario is an explicit list of potential calls, not a prediction of which
calls the runtime will make. This code does not reserve or spend money.
"""

from dataclasses import dataclass, field
from decimal import Decimal

from app.providers.ai.routing import RouteProfile, compare_routes


@dataclass(frozen=True)
class TextStage:
    phase: str
    schema: dict = field(repr=False)
    text: str = field(repr=False)
    prompt: str = field(repr=False)


@dataclass(frozen=True)
class JobEstimate:
    baseline_bound_sar: Decimal
    suggested_bound_sar: Decimal
    generation_profile: str
    planned_calls: int
    within_budget: bool
    reason: str

    @property
    def bound_difference_sar(self) -> Decimal:
        return self.baseline_bound_sar - self.suggested_bound_sar


def compare_job(
    baseline: RouteProfile,
    alternatives: tuple[RouteProfile, ...],
    *,
    task_id: str,
    stages: tuple[TextStage, ...],
    budget_sar: Decimal,
) -> JobEstimate:
    """Compare complete explicit scenarios; repair and review stay pinned."""
    if (
        not isinstance(budget_sar, Decimal)
        or not budget_sar.is_finite()
        or budget_sar <= 0
        or type(stages) is not tuple
        or not 1 <= len(stages) <= 5
        or any(not isinstance(stage, TextStage) for stage in stages)
        or stages[0].phase != "generation"
        or any(stage.phase not in {"repair", "review"} for stage in stages[1:])
        or any(
            not isinstance(stage.schema, dict)
            or not isinstance(stage.text, str)
            or not isinstance(stage.prompt, str)
            for stage in stages
        )
    ):
        raise ValueError("invalid job cost scenario")
    estimates = [
        compare_routes(
            baseline,
            alternatives,
            task_id=task_id,
            phase=stage.phase,
            operation="text",
            schema=stage.schema,
            text=stage.text,
            prompt=stage.prompt,
        )
        for stage in stages
    ]
    original = sum((item.baseline_bound_sar for item in estimates), Decimal("0"))
    suggested = sum((item.suggested_bound_sar for item in estimates), Decimal("0"))
    within_budget = suggested <= budget_sar
    return JobEstimate(
        baseline_bound_sar=original,
        suggested_bound_sar=suggested,
        generation_profile=estimates[0].suggested_profile,
        planned_calls=len(stages),
        within_budget=within_budget,
        reason=estimates[0].reason if within_budget else "scenario_over_budget",
    )
