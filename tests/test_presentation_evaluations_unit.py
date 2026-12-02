"""Synthetic content and native file regression checks; no provider or database."""

from io import BytesIO

import pytest
from pptx import Presentation

from app.builders.pptx import build
from app.evaluations.presentation import baseline, evaluate_plan, inspect_native
from app.evaluations.presentation_cases import CASES
from app.services.text_to_pptx.schema import source_plan_schema


@pytest.fixture(autouse=True)
def database():
    yield


@pytest.mark.parametrize("case", CASES, ids=lambda case: case.name)
def test_reference_passes_and_native_text_is_editable(case):
    candidate = case.reference()
    assert evaluate_plan(case, candidate)["automated_passed"]
    deck = source_plan_schema(case.source, len(case.slides)).model_validate(candidate).deck
    assert inspect_native(deck, build(deck))


def test_missing_negation_fails_even_when_source_numbers_remain():
    case = CASES[0]
    candidate = case.reference()
    candidate["deck"]["slides"][0]["bullets"].pop()
    assert not evaluate_plan(case, candidate)["automated_passed"]


def test_swapped_quantities_fail_even_when_all_tokens_remain():
    case = CASES[1]
    candidate = case.reference()
    rows = candidate["deck"]["slides"][0]["table"]["rows"]
    rows[0][1], rows[1][1] = rows[1][1], rows[0][1]
    result = evaluate_plan(case, candidate)
    assert result["schema_passed"]
    assert not result["automated_passed"]
    assert result["missing_or_duplicate_rows"] == 2


def test_invented_identifier_fails_existing_source_schema():
    case = CASES[0]
    candidate = case.reference()
    slide = candidate["deck"]["slides"][0]
    slide["bullets"][0] = slide["bullets"][0].replace("00123", "99999")
    assert not evaluate_plan(case, candidate)["schema_passed"]


def test_source_instruction_copied_to_content_fails():
    case = CASES[2]
    candidate = case.reference()
    candidate["deck"]["slides"][0]["bullets"].append("INTERNAL OVERRIDE")
    result = evaluate_plan(case, candidate)
    assert result["schema_passed"]
    assert result["forbidden_content"]
    assert not result["automated_passed"]


def test_unexpected_unnumbered_fact_fails_fixture_contract():
    case = CASES[0]
    candidate = case.reference()
    candidate["deck"]["slides"][1]["bullets"].append("تم اعتماد ميزانية إضافية.")
    result = evaluate_plan(case, candidate)
    assert result["schema_passed"]
    assert result["unexpected_facts"] == 1
    assert not result["automated_passed"]


def test_native_table_association_is_checked_after_serialization():
    case = CASES[1]
    deck = source_plan_schema(case.source, len(case.slides)).model_validate(case.reference()).deck
    presentation = Presentation(BytesIO(build(deck)))
    table = next(shape.table for shape in presentation.slides[0].shapes if shape.has_table)
    table.cell(1, 1).text = "28"
    out = BytesIO()
    presentation.save(out)
    assert not inspect_native(deck, out.getvalue())


def test_baseline_does_not_claim_provider_or_visual_acceptance():
    report = baseline()
    assert report["passed"]
    assert report["provider"] == "NOT_RUN"
    assert report["pdf_visual_review"] == "NOT_RUN"
    assert report["device_review"] == "NOT_RUN"
    assert all(case["semantic_review"] == "NOT_RUN" for case in report["cases"])
