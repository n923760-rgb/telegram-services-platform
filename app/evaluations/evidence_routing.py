"""Shadow route recommendation with archived presentation fixture evidence.

Trusted operators supply profile/configuration bindings. This does not attest
the provider identity, verify billing evidence or authorize production routing.
"""

from dataclasses import dataclass
from decimal import Decimal

from app.evaluations.model_comparison import FINGERPRINT, ModelTrial, assess, compare
from app.providers.ai.job_estimate import TextStage, compare_job
from app.providers.ai.routing import RouteProfile

TASK = "presentation.plan:v1"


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
) -> dict:
    """Require task eligibility, archived fixture quality and lower reported cost."""
    if (
        not isinstance(baseline, ArchivedRoute)
        or type(alternatives) is not tuple
        or len(alternatives) > 8
        or any(not isinstance(item, ArchivedRoute) for item in alternatives)
    ):
        raise ValueError("invalid archived routes")
    routes = (baseline, *alternatives)
    ids = {item.profile.profile_id for item in routes}
    fingerprints = {item.configuration_fingerprint for item in routes}
    if len(ids) != len(routes) or len(fingerprints) != len(routes):
        raise ValueError("duplicate archived route")
    # Assess the baseline even when no alternatives are supplied.
    original = assess(baseline.trial, case_budget_sar=case_budget_sar)
    eligible = []
    evidence = {}
    for item in sorted(alternatives, key=lambda value: value.profile.profile_id):
        comparison = compare(baseline.trial, item.trial, case_budget_sar=case_budget_sar)
        name = item.profile.profile_id
        if TASK not in item.profile.qualified_tasks:
            evidence[name] = "task_not_qualified"
        elif not comparison["candidate_for_further_review"]:
            evidence[name] = "archived_evidence_insufficient"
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
        "candidate_for_further_review": (
            estimate.within_budget
            and original["fixture_passed"]
            and estimate.generation_profile != baseline.profile.profile_id
        ),
        "evidence": evidence,
        "usage_evidence_verified": False,
        "configuration_binding_verified": False,
        "production_qualified": False,
    }
