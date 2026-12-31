"""Generate editable business documents using the existing paired delivery path."""

from decimal import Decimal

from app.builders.business_documents import (
    Invoice,
    Quotation,
    invoice_document,
    proposal_document,
    quotation_document,
)
from app.core.i18n import tr, translations
from app.services.base import BaseService, InputField, InputSchema
from app.services.business_documents.schema import parse
from app.services.document_results import word_pdf_result


class BusinessDocuments(BaseService):
    slug = "business_documents"
    version = "2"
    category = "professional"
    menu_order = 45
    admin_only = False
    enabled_by_default = False
    requires_ai = False
    price_sar = Decimal("3.00")
    name_ar = tr("business_docs_name")
    name_en = tr("business_docs_name", "en")
    description_ar = tr("business_docs_description")
    description_en = tr("business_docs_description", "en")
    worker_requirements = ("office_export",)
    input_schema = InputSchema(
        fields=[
            InputField(
                name="kind",
                prompt_key="business_docs_kind",
                choices=["quotation", "proposal", "invoice"],
                choice_keys=[
                    "business_docs_quote",
                    "business_docs_proposal",
                    "business_docs_invoice",
                ],
            ),
            InputField(
                name="language",
                prompt_key="business_docs_language",
                choices=["ar", "en"],
                choice_keys=["arabic", "english"],
            ),
            InputField(
                name="reference",
                prompt_key="business_docs_reference",
                single_line=True,
                max_length=200,
            ),
            InputField(
                name="supplier",
                prompt_key="business_docs_supplier",
                single_line=True,
                max_length=200,
            ),
            InputField(
                name="customer",
                prompt_key="business_docs_customer",
                single_line=True,
                max_length=200,
            ),
            InputField(
                name="issued_on",
                prompt_key="business_docs_date",
                single_line=True,
                max_length=10,
            ),
            InputField(
                name="entries",
                prompt_key="business_docs_entries",
                max_length=7500,
                when={"kind": ["quotation", "invoice"]},
            ),
            InputField(
                name="valid_until",
                prompt_key="business_docs_valid_until",
                required=False,
                single_line=True,
                max_length=10,
                when={"kind": ["quotation"]},
            ),
            InputField(
                name="due_on",
                prompt_key="business_docs_due_on",
                required=False,
                single_line=True,
                max_length=10,
                when={"kind": ["invoice"]},
            ),
            InputField(
                name="subject",
                prompt_key="business_docs_subject",
                single_line=True,
                max_length=200,
                when={"kind": ["proposal"]},
            ),
            InputField(
                name="objective",
                prompt_key="business_docs_objective",
                single_line=True,
                max_length=1000,
                when={"kind": ["proposal"]},
            ),
            InputField(
                name="deliverables",
                prompt_key="business_docs_deliverables",
                when={"kind": ["proposal"]},
            ),
            InputField(
                name="exclusions",
                prompt_key="business_docs_exclusions",
                required=False,
                max_length=10010,
                when={"kind": ["proposal"]},
            ),
            InputField(
                name="schedule",
                prompt_key="business_docs_schedule",
                required=False,
                max_length=10010,
                when={"kind": ["proposal"]},
            ),
            InputField(
                name="terms", prompt_key="business_docs_terms", required=False, max_length=10010
            ),
        ]
    )

    @classmethod
    def needs_ai(cls, inputs):
        cls.input_schema.validate_inputs(inputs)
        parse(inputs)
        return False

    async def run(self, inputs):
        self.input_schema.validate_inputs(inputs)
        values = parse(inputs)
        if isinstance(values, Quotation):
            document, filename = quotation_document(values), "quotation"
        elif isinstance(values, Invoice):
            document, filename = invoice_document(values), "invoice"
        else:
            document, filename = proposal_document(values), "proposal"
        return await word_pdf_result(
            self.runtime,
            document,
            filename=filename,
            preview=tr("business_docs_preview"),
            preview_localizations=translations("business_docs_preview"),
        )


SERVICE = BusinessDocuments
