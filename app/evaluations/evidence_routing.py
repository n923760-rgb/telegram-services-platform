"""Shadow route recommendation with archived presentation fixture evidence.

Trusted operators supply profile/configuration bindings. This does not attest
the provider identity, verify billing evidence or authorize production routing.
"""

from dataclasses import dataclass
from decimal import Decimal

from app.evaluations.ai_archive_native import inspect_archive_native
from app.evaluations.model_comparison import (
    FINGERPRINT,
    ModelTrial,
    assess,
    compare,
    compare_operational,
)
from app.providers.ai.job_estimate import TextStage, compare_job
from app.providers.ai.routing import RouteProfile

TASK = "presentation.plan:v1"
# The existing gateway's longest quality-reviewed generation path: the first
# review may need schema repair, followed by one generation correction and a
# final review. This is a caller-supplied cost scenario, not a runtime estimate.
MAXIMUM_CALL_PATH = ("generation", "review", "review", "repair", "review")


@dataclass(frozen=True)
class ArchivedRoute:
    profile: RouteProfile
    configuration_fingerprint: str
    trial: ModelTrial

    def __post_init__(self):
        if (
            not isinstance(self.profile, RouteProfile)
            or not isinstance(self.configuration_fingerprint, str)
            or not FINGERPRINT.fullmatch(self.configuration_fingerprint)
            or not isinstance(self.trial, ModelTrial)
            or self.configuration_fingerprint != self.trial.configuration_fingerprint
        ):
            raise ValueError("invalid archived route binding")


def recommend(
    baseline: ArchivedRoute,
    alternatives: tuple[ArchivedRoute, ...],
    *,
    stages: tuple[TextStage, ...],
    budget_sar: Decimal,
    case_budget_sar: Decimal,
    strict_review: bool = False,
) -> dict:
    """Require task eligibility, archived fixture quality and lower reported cost."""
    if (
        type(strict_review) is not bool
        or not isinstance(baseline, ArchivedRoute)
        or type(alternatives) is not tuple
        or len(alternatives) > 8
        or any(not isinstance(item, ArchivedRoute) for item in alternatives)
    ):
        raise ValueError("invalid archived routes")
    if strict_review and (
        type(stages) is not tuple
        or any(not isinstance(stage, TextStage) for stage in stages)
        or tuple(stage.phase for stage in stages) != MAXIMUM_CALL_PATH
    ):
        raise ValueError("strict review requires maximum call path")
    routes = (baseline, *alternatives)
    ids = {item.profile.profile_id for item in routes}
    fingerprints = {item.configuration_fingerprint for item in routes}
    if len(ids) != len(routes) or len(fingerprints) != len(routes):
        raise ValueError("duplicate archived route")
    # Assess the baseline even when no alternatives are supplied.
    original = assess(baseline.trial, case_budget_sar=case_budget_sar)
    eligible = []
    evidence = {}
    native_baseline = inspect_archive_native(baseline.trial) if strict_review else None
    for item in sorted(alternatives, key=lambda value: value.profile.profile_id):
        comparison = compare(baseline.trial, item.trial, case_budget_sar=case_budget_sar)
        name = item.profile.profile_id
        if TASK not in item.profile.qualified_tasks:
            evidence[name] = "task_not_qualified"
        elif not comparison["candidate_for_further_review"]:
            evidence[name] = "archived_evidence_insufficient"
        elif (
            strict_review
            and not compare_operational(
                baseline.trial, item.trial, case_budget_sar=case_budget_sar
            )["candidate_for_operational_review"]
        ):
            evidence[name] = "operational_evidence_insufficient"
        elif strict_review and (
            native_baseline["status"] != "PASS"
            or inspect_archive_native(item.trial)["status"] != "PASS"
        ):
            evidence[name] = "native_quality_insufficient"
        else:
            evidence[name] = "eligible_for_cost_comparison"
            eligible.append(item.profile)
    estimate = compare_job(
        baseline.profile,
        tuple(eligible),
        task_id=TASK,
        stages=stages,
        budget_sar=budget_sar,
    )
    return {
        "task": TASK,
        "baseline_fixture_passed": original["fixture_passed"],
        "candidate_profile": estimate.generation_profile,
        "baseline_bound_sar": str(estimate.baseline_bound_sar),
        "candidate_bound_sar": str(estimate.suggested_bound_sar),
        "within_budget": estimate.within_budget,
        "planned_calls": estimate.planned_calls,
        "candidate_for_further_review": (
            estimate.within_budget
            and original["fixture_passed"]
            and estimate.generation_profile != baseline.profile.profile_id
        ),
        "evidence": evidence,
        "strict_review": strict_review,
        "rendered_review": "NOT_RUN",
        "human_review": "NOT_RUN",
        "usage_evidence_verified": False,
        "configuration_binding_verified": False,
        "production_qualified": False,
    }
