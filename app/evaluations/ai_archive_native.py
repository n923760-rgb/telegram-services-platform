"""Native readback of the same synthetic archive used for route comparison."""

from app.builders.pptx import build
from app.evaluations.presentation import evaluate_plan, inspect_native
from app.evaluations.presentation_cases import CASES
from app.evaluations.presentation_design_quality import inspect_design
from app.evaluations.presentation_text_fit import inspect_text_fit
from app.evaluations.presentation_visual import inspect_geometry
from app.services.text_to_pptx.schema import source_plan_schema


def inspect_archive_native(batch) -> dict:
    """Only call after the existing archive assessor has validated the batch."""
    trials = {item.case_id: item for item in batch.trials}
    results = {}
    for case in CASES:
        candidate = trials[case.name].candidate
        try:
            if not evaluate_plan(case, candidate)["automated_passed"]:
                results[case.name] = "FAIL"
                continue
            schema = source_plan_schema(case.source, len(case.slides))
            deck = schema.model_validate(candidate).deck
            data = build(deck, theme="evergreen")
            passed = (
                inspect_native(deck, data)
                and inspect_geometry(data)["passed"]
                and inspect_text_fit(data)["passed"]
                and inspect_design(data, theme="evergreen")["passed"]
            )
            results[case.name] = "PASS" if passed else "FAIL"
        except Exception:
            # Diagnostic failures must never leak candidate data or allow a route.
            results[case.name] = "FAIL"
    return {
        "status": "PASS" if all(value == "PASS" for value in results.values()) else "FAIL",
        "cases": results,
        "rendered_review": "NOT_RUN",
        "human_review": "NOT_RUN",
    }
