"""Customer outcome groups over registered service plugins.

Workflows are presentation-only: they never submit orders, reserve funds or
rewrite service inputs. Existing service slugs remain canonical for orders,
checks and delivery.
"""

import re
from dataclasses import dataclass

MAX_WORKFLOWS = 16


@dataclass(frozen=True)
class WorkflowChoice:
    key: str
    service_slug: str
    label_key: str
    preset: tuple[tuple[str, str], ...] = ()
    description_key: str | None = None

    def defaults(self):
        return dict(self.preset)


@dataclass(frozen=True)
class Workflow:
    slug: str
    name_key: str
    description_key: str
    menu_order: int
    choices: tuple[WorkflowChoice, ...]
    section: str = "services"


WORKFLOWS = (
    Workflow(
        slug="professional_document",
        name_key="workflow_document_name",
        description_key="workflow_document_description",
        menu_order=10,
        choices=(
            WorkflowChoice(
                "word",
                "text_to_office",
                "workflow_choice_word",
                preset=(("target", "word"),),
            ),
            WorkflowChoice("pdf", "text_to_pdf", "pdf_name"),
            WorkflowChoice("pptx", "text_to_pptx", "pptx_name"),
            WorkflowChoice(
                "word_pdf",
                "text_to_word_pdf",
                "workflow_choice_word_pdf",
                preset=(("output_format", "both"),),
            ),
        ),
    ),
    Workflow(
        slug="cv",
        name_key="cv_name",
        description_key="workflow_cv_description",
        menu_order=20,
        choices=(
            WorkflowChoice(
                "cv_pdf",
                "cv_formatting",
                "cv_edit_pdf",
                preset=(("mode", "edit_pdf"),),
                description_key="workflow_choice_cv_pdf_description",
            ),
            WorkflowChoice(
                "cv_text",
                "cv_formatting",
                "cv_edit_text",
                preset=(("mode", "edit_text"),),
                description_key="workflow_choice_cv_text_description",
            ),
            WorkflowChoice(
                "cv_new",
                "cv_formatting",
                "cv_create",
                preset=(("mode", "create"),),
                description_key="workflow_choice_cv_new_description",
            ),
        ),
    ),
    Workflow(
        slug="meeting_minutes",
        name_key="minutes_name",
        description_key="workflow_minutes_description",
        menu_order=30,
        choices=(WorkflowChoice("minutes", "meeting_minutes", "minutes_name"),),
    ),
    Workflow(
        slug="data_to_excel",
        name_key="workflow_data_name",
        description_key="workflow_data_description",
        menu_order=40,
        choices=(
            WorkflowChoice("csv", "csv_review", "csv_review_name"),
            WorkflowChoice("pdf_tables", "pdf_tables_excel", "pdf_tables_name"),
        ),
    ),
    Workflow(
        slug="text_studio",
        name_key="workflow_text_name",
        description_key="workflow_text_description",
        menu_order=50,
        choices=(
            WorkflowChoice("edit", "text_editing", "text_editing_name"),
            WorkflowChoice("summary", "text_summary", "text_summary_name"),
            WorkflowChoice("translate", "text_translation", "text_translation_name"),
        ),
    ),
    Workflow(
        slug="file_tools",
        name_key="workflow_files_name",
        description_key="workflow_files_description",
        menu_order=60,
        choices=(
            WorkflowChoice("pdf_tools", "pdf_tools", "pdf_tools_name"),
            WorkflowChoice("pdf_to_word", "pdf_to_word", "pdf_to_word_name"),
            WorkflowChoice("images_to_pdf", "images_to_pdf", "images_pdf_name"),
            WorkflowChoice("ocr", "image_to_text", "ocr_name"),
            WorkflowChoice(
                "enhance",
                "document_image_enhancement",
                "document_image_name",
            ),
        ),
    ),
    Workflow(
        slug="business_card",
        name_key="workflow_card_name",
        description_key="workflow_card_description",
        menu_order=70,
        choices=(
            WorkflowChoice("card", "interactive_card", "card_name"),
            WorkflowChoice("qr", "qr_codes", "qr_name"),
        ),
    ),
    Workflow(
        slug="product_presentations",
        name_key="workflow_presentations_name",
        description_key="workflow_presentations_description",
        menu_order=110,
        section="products",
        choices=(
            WorkflowChoice(
                "product_pptx",
                "text_to_pptx",
                "workflow_product_pptx",
                description_key="workflow_product_pptx_description",
            ),
        ),
    ),
    Workflow(
        slug="product_cards",
        name_key="workflow_cards_name",
        description_key="workflow_cards_description",
        menu_order=120,
        section="products",
        choices=(
            WorkflowChoice(
                "product_card",
                "interactive_card",
                "workflow_product_card",
                preset=(("mode", "direct"),),
                description_key="workflow_product_card_description",
            ),
            WorkflowChoice(
                "product_qr",
                "qr_codes",
                "workflow_product_qr",
                description_key="workflow_product_qr_description",
            ),
        ),
    ),
    Workflow(
        slug="product_bundles",
        name_key="workflow_bundles_name",
        description_key="workflow_bundles_description",
        menu_order=130,
        section="products",
        choices=(
            WorkflowChoice(
                "product_bundle",
                "text_to_word_pdf",
                "workflow_product_bundle",
                preset=(("output_format", "both"),),
                description_key="workflow_product_bundle_description",
            ),
        ),
    ),
)

WORKFLOW_BY_SLUG = {workflow.slug: workflow for workflow in WORKFLOWS}


def _catalog_keys():
    from app.core.i18n import CATALOGS

    return CATALOGS


def _require_label(label_key, keys):
    if any(label_key not in keys[lang] for lang in ("ar", "en")):
        raise ValueError("missing workflow i18n")


def validate_workflows(types, workflows=WORKFLOWS, exempt=("echo",)):
    """Validate grouping against registered plugins without mutating policy.

    Every customer-requestable service must appear once; admin-only and
    replaced plugins must not appear. ``echo`` is an internal verification
    plugin (explicitly exempt so tests may treat it as a synthetic public
    plugin without changing product grouping). New plugins therefore need an
    explicit outcome decision instead of silently increasing root-menu sprawl.
    """
    if not workflows or len(workflows) > MAX_WORKFLOWS:
        raise ValueError("invalid workflow count")
    catalogs = _catalog_keys()
    seen_slugs, seen_services, service_choices = set(), set(), {}
    for workflow in workflows:
        if not re.fullmatch(r"[a-z][a-z0-9_]{0,39}", workflow.slug):
            raise ValueError("invalid workflow slug")
        if workflow.slug in seen_slugs or not workflow.choices:
            raise ValueError("invalid workflow definition")
        if workflow.section not in {"services", "products"}:
            raise ValueError("invalid workflow section")
        seen_slugs.add(workflow.slug)
        if type(workflow.menu_order) is not int or not 0 <= workflow.menu_order <= 1000:
            raise ValueError("invalid workflow order")
        _require_label(workflow.name_key, catalogs)
        _require_label(workflow.description_key, catalogs)
        seen_choice_keys = set()
        for choice in workflow.choices:
            if not re.fullmatch(r"[a-z][a-z0-9_]{0,39}", choice.key):
                raise ValueError("invalid workflow choice")
            if choice.key in seen_choice_keys:
                raise ValueError("duplicate workflow choice")
            seen_choice_keys.add(choice.key)
            seen_services.add(choice.service_slug)
            service_choices.setdefault(choice.service_slug, []).append(
                (workflow.slug, choice.key, choice.preset)
            )
            _require_label(choice.label_key, catalogs)
            if choice.description_key:
                _require_label(choice.description_key, catalogs)
            plugin = types.get(choice.service_slug)
            if (
                plugin is None
                or getattr(plugin, "replaced_by", None) is not None
                or getattr(plugin, "admin_only", False) is True
            ):
                raise ValueError("workflow references unavailable service")
            if choice.preset:
                from app.services.base import active_field

                preset = choice.defaults()
                fields = plugin.input_schema.conversation()
                names = [field.name for field in fields]
                if any(not isinstance(key, str) or key not in names for key in preset) or any(
                    not isinstance(value, str) for value in preset.values()
                ):
                    raise ValueError("invalid workflow preset")
                index = 0
                while index < len(fields) and fields[index].name in preset:
                    field = fields[index]
                    value = preset[field.name]
                    if not active_field(field, preset) or (
                        field.choices and value not in field.choices
                    ):
                        raise ValueError("invalid workflow preset")
                    index += 1
                if any(field.name in preset for field in fields[index:]):
                    raise ValueError("workflow preset must be a leading prefix")
    for uses in service_choices.values():
        if len(uses) == 1:
            continue
        by_workflow = {}
        for item in uses:
            by_workflow.setdefault(item[0], []).append(item)
        for group in by_workflow.values():
            if len(group) > 1 and (
                any(not item[2] for item in group) or len({item[2] for item in group}) != len(group)
            ):
                raise ValueError("duplicate workflow choice")
    customer = {
        slug
        for slug, plugin in types.items()
        if getattr(plugin, "replaced_by", None) is None
        and getattr(plugin, "admin_only", False) is False
        and slug not in exempt
    }
    if seen_services != customer:
        raise ValueError("customer services are not fully grouped")
    return True


def choice_for(workflow_slug, choice_key):
    workflow = WORKFLOW_BY_SLUG.get(workflow_slug)
    if not workflow:
        return None
    return next((c for c in workflow.choices if c.key == choice_key), None)


def workflows_for_service(service_slug):
    return tuple(
        (workflow, choice)
        for workflow in WORKFLOWS
        for choice in workflow.choices
        if choice.service_slug == service_slug
    )


def group_workflows(services):
    """Return localized outcome groups in menu order for offered services only."""
    from app.core.i18n import tr

    by_slug = {item["slug"]: item for item in services}
    grouped = []
    for workflow in sorted(WORKFLOWS, key=lambda item: item.menu_order):
        choices = [
            {
                "key": choice.key,
                "label_key": choice.label_key,
                "label_ar": tr(choice.label_key, "ar"),
                "label_en": tr(choice.label_key, "en"),
                "description_ar": tr(choice.description_key, "ar")
                if choice.description_key
                else None,
                "description_en": tr(choice.description_key, "en")
                if choice.description_key
                else None,
                "service": by_slug[choice.service_slug],
            }
            for choice in workflow.choices
            if choice.service_slug in by_slug
        ]
        if not choices:
            continue
        grouped.append(
            {
                "slug": workflow.slug,
                "name_key": workflow.name_key,
                "name_ar": tr(workflow.name_key, "ar"),
                "name_en": tr(workflow.name_key, "en"),
                "description_key": workflow.description_key,
                "description_ar": tr(workflow.description_key, "ar"),
                "description_en": tr(workflow.description_key, "en"),
                "menu_order": workflow.menu_order,
                "section": workflow.section,
                "choices": choices,
            }
        )
    return grouped


def preset_index(schema, preset):
    """Return the first field index after a validated leading preset prefix."""
    from app.services.base import active_field

    fields = schema.conversation()
    index = 0
    while index < len(fields) and fields[index].name in preset:
        field = fields[index]
        value = preset[field.name]
        if not active_field(field, preset) or (field.choices and value not in field.choices):
            raise ValueError("invalid workflow preset")
        index += 1
    if any(field.name in preset for field in fields[index:]):
        raise ValueError("invalid workflow preset")
    return index
