"""Workflow outcome grouping and registry coverage contracts."""

from dataclasses import replace

import pytest

from app.ops.service_portfolio import customer_slugs
from app.services.registry import registry
from app.workflows import (
    WORKFLOWS,
    choice_for,
    group_workflows,
    validate_workflows,
    workflows_for_service,
)


def test_all_customer_services_grouped_once():
    slugs = [slug for slug in customer_slugs() if slug != "echo"]
    assert len(slugs) == 19
    validate_workflows(registry.types)
    covered = [c.service_slug for wf in WORKFLOWS for c in wf.choices]
    assert len(set(covered)) == 19
    assert sorted(set(covered)) == slugs
    assert len(covered) == 23
    assert not set(covered) & {
        "echo",
        "local_ocr",
        "hosted_profile",
    }


def test_workflow_definition_shape_and_lookup():
    assert len(WORKFLOWS) == 8
    assert [wf.menu_order for wf in WORKFLOWS] == sorted(wf.menu_order for wf in WORKFLOWS)
    assert all(wf.choices for wf in WORKFLOWS)
    assert choice_for("professional_document", "word").service_slug == "text_to_office"
    assert choice_for("professional_document", "missing") is None
    assert choice_for("missing", "word") is None
    cv_workflow = next(wf for wf in WORKFLOWS if wf.slug == "cv")
    assert [c.key for c in cv_workflow.choices] == [
        "cv_pdf",
        "cv_text",
        "cv_new",
    ]
    business = next(wf for wf in WORKFLOWS if wf.slug == "business_documents")
    assert [c.key for c in business.choices] == ["quotation", "proposal", "invoice"]
    assert [c.defaults() for c in business.choices] == [
        {"kind": "quotation"},
        {"kind": "proposal"},
        {"kind": "invoice"},
    ]
    assert registry.types["business_documents"].admin_only is False
    assert choice_for("cv", "cv_pdf").defaults() == {"mode": "edit_pdf"}
    assert choice_for("cv", "cv_text").defaults() == {"mode": "edit_text"}
    assert choice_for("cv", "cv_new").defaults() == {"mode": "create"}
    assert choice_for("cv", "cv_pdf").description_key == "workflow_choice_cv_pdf_description"
    assert choice_for("cv", "cv_text").description_key == "workflow_choice_cv_text_description"
    assert [(wf.slug, choice.key) for wf, choice in workflows_for_service("csv_review")] == [
        ("data_to_excel", "csv")
    ]


def test_missing_customer_service_grouping_is_rejected():
    workflows = tuple(wf for wf in WORKFLOWS if wf.slug != "cv")
    with pytest.raises(ValueError, match="not fully grouped"):
        validate_workflows(registry.types, workflows)


def test_duplicate_service_choice_is_rejected():
    duplicate = replace(
        WORKFLOWS[0],
        choices=(
            *WORKFLOWS[0].choices,
            replace(WORKFLOWS[0].choices[0], key="duplicate"),
        ),
    )
    with pytest.raises(ValueError, match="duplicate workflow choice"):
        validate_workflows(registry.types, (duplicate, *WORKFLOWS[1:]))


def test_group_workflows_filters_unavailable_services_and_orders_outcomes():
    services = [
        {"slug": "text_editing", "name_ar": "تحرير"},
        {"slug": "qr_codes", "name_ar": "رموز"},
        {"slug": "csv_review", "name_ar": "CSV"},
    ]
    groups = group_workflows(services)
    assert [group["slug"] for group in groups] == [
        "data_to_excel",
        "text_studio",
        "business_card",
    ]
    assert [choice["service"]["slug"] for group in groups for choice in group["choices"]] == [
        "csv_review",
        "text_editing",
        "qr_codes",
    ]
    assert groups[0]["choices"][0]["key"] == "csv"
    assert groups[0]["choices"][0]["label_key"] == "csv_review_name"
    assert groups[0]["name_ar"] == "بيانات إلى Excel"
    assert groups[0]["name_en"] == "Data to Excel"
    assert groups[0]["choices"][0]["label_ar"] == "تنظيف ومراجعة CSV"
    assert groups[0]["choices"][0]["label_en"]
    assert group_workflows([]) == []


def test_document_choice_presets_are_leading_and_valid():
    from app.services.base import active_field
    from app.services.cv_formatting.service import CvFormatting  # noqa: F401
    from app.services.text_to_office.service import TextToOffice
    from app.services.text_to_word_pdf.service import TextToWordPdf
    from app.workflows import preset_index

    word = choice_for("professional_document", "word")
    assert word.defaults() == {"target": "word"}
    schema = TextToOffice.input_schema
    assert preset_index(schema, word.defaults()) == 1
    fields = schema.conversation()
    assert fields[0].name == "target" and active_field(fields[0], word.defaults())

    both = choice_for("professional_document", "word_pdf")
    assert both.defaults() == {"output_format": "both"}
    assert preset_index(TextToWordPdf.input_schema, both.defaults()) == 1


def test_digital_products_main_section_is_ready_and_empty():
    assert all(workflow.section == "services" for workflow in WORKFLOWS)
    assert not any(workflow.section == "products" for workflow in WORKFLOWS)
    broken = replace(WORKFLOWS[0], section="unknown")
    with pytest.raises(ValueError, match="invalid workflow section"):
        validate_workflows(registry.types, (broken, *WORKFLOWS[1:]))
