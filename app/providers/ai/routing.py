"""Offline comparison of explicitly qualified model routes.

Only trusted callers may supply profiles. This module never sends a request,
reserves money, changes a provider, or authorizes a production route.
"""

import json
import re
from dataclasses import dataclass, field
from decimal import Decimal

from app.providers.ai.base import AIProvider

PROFILE_ID = re.compile(r"[a-zA-Z0-9_.:-]{1,80}")
PHASES = frozenset({"generation", "repair", "review"})
OPERATIONS = frozenset({"text", "translation", "image"})


@dataclass(frozen=True)
class RouteProfile:
    profile_id: str
    provider: AIProvider = field(repr=False, compare=False)
    qualified_tasks: frozenset[str] = frozenset()
    max_request_bytes: int = 0

    def __post_init__(self):
        if (
            not isinstance(self.profile_id, str)
            or not PROFILE_ID.fullmatch(self.profile_id)
            or not isinstance(self.provider, AIProvider)
            or type(self.qualified_tasks) is not frozenset
            or len(self.qualified_tasks) > 32
            or any(
                not isinstance(task, str) or not PROFILE_ID.fullmatch(task)
                for task in self.qualified_tasks
            )
            or type(self.max_request_bytes) is not int
            or not 0 <= self.max_request_bytes <= 1000000
        ):
            raise ValueError("invalid route profile")


@dataclass(frozen=True)
class RouteEstimate:
    baseline_profile: str
    suggested_profile: str
    baseline_bound_sar: Decimal
    suggested_bound_sar: Decimal
    reason: str

    @property
    def bound_difference_sar(self) -> Decimal:
        return self.baseline_bound_sar - self.suggested_bound_sar


def _bound(profile, schema, text, prompt, images):
    # Trusted providers must implement upper_bound as a local calculation.
    value = profile.provider.upper_bound(schema, text, prompt, images)
    if not isinstance(value, Decimal) or not value.is_finite() or value <= 0:
        raise ValueError("invalid route cost bound")
    return value


def compare_routes(
    baseline: RouteProfile,
    alternatives: tuple[RouteProfile, ...],
    *,
    task_id: str,
    phase: str,
    operation: str,
    schema: dict,
    text: str,
    prompt: str,
    images: list[bytes] | None = None,
) -> RouteEstimate:
    """Compare only qualified initial text generation; keep all other routes pinned."""
    if (
        not isinstance(baseline, RouteProfile)
        or type(alternatives) is not tuple
        or len(alternatives) > 8
        or any(not isinstance(profile, RouteProfile) for profile in alternatives)
        or not isinstance(task_id, str)
        or not PROFILE_ID.fullmatch(task_id)
        or not isinstance(phase, str)
        or phase not in PHASES
        or not isinstance(operation, str)
        or operation not in OPERATIONS
        or not isinstance(schema, dict)
        or not isinstance(text, str)
        or not isinstance(prompt, str)
        or (images is not None and type(images) is not list)
    ):
        raise ValueError("invalid routing request")
    ids = [baseline.profile_id, *(profile.profile_id for profile in alternatives)]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate route profile")
    images = images or []
    if any(not isinstance(image, bytes) for image in images):
        raise ValueError("invalid routing images")
    baseline_bound = _bound(baseline, schema, text, prompt, images)
    chosen, chosen_bound = baseline.profile_id, baseline_bound
    reason = "pinned_baseline"
    if phase == "generation" and operation == "text" and not images:
        # A measured payload envelope, not a tokenizer/context-window guarantee.
        size = len((text + prompt + json.dumps(schema, ensure_ascii=False)).encode("utf-8"))
        reason = "no_qualified_saving"
        for profile in sorted(alternatives, key=lambda item: item.profile_id):
            if task_id not in profile.qualified_tasks or size > profile.max_request_bytes:
                continue
            bound = _bound(profile, schema, text, prompt, images)
            if bound < chosen_bound:
                chosen, chosen_bound = profile.profile_id, bound
                reason = "qualified_lower_bound"
    return RouteEstimate(baseline.profile_id, chosen, baseline_bound, chosen_bound, reason)
