from decimal import Decimal
from io import BytesIO

from pydantic import ValidationError
from pypdf import PdfReader

from app.builders import word
from app.builders.word_content import inspect_word_content
from app.core.i18n import tr, translations
from app.services.base import BaseService, InputField, InputSchema, Result, ServiceError
from app.services.pdf_to_word.layout import include_conversion_title, opening_title
from app.services.pdf_to_word.prompt import PDF_TO_WORD
from app.services.pdf_to_word.schema import Inputs, source_plan_schema
from app.services.pdf_to_word.source import extract_source


class PdfToWord(BaseService):
    version = "9"
    slug = "pdf_to_word"
    menu_order = 20
    category = "pdf"
    name_ar = tr("pdf_to_word_name")
    name_en = tr("pdf_to_word_name", "en")
    description_ar = tr("pdf_to_word_description")
    description_en = tr("pdf_to_word_description", "en")
    price_sar = Decimal("5.00")
    requires_ai = True
    enabled_by_default = False
    input_schema = InputSchema(
        fields=[InputField(name="pdf", kind="file", prompt_key="pdf_to_word_file")]
    )

    async def run(self, inputs):
        values = Inputs.model_validate(inputs)
        data = self.runtime.storage.read(values.pdf)
        try:
            reader = PdfReader(BytesIO(data), strict=True)
            source = extract_source(reader)
        except ServiceError:
            raise
        except Exception:
            raise ServiceError("file_invalid") from None
        # Synthetic page markers guide the model but are not customer facts.
        text = source.prompt_text
        source_text = source.source_text
        schema = source_plan_schema(source_text)
        plan = await self.runtime.ai.extract(schema, text, PDF_TO_WORD)
        try:
            # Recheck injected providers too, before any builder/storage writes.
            plan = schema.model_validate(plan.model_dump(mode="json"))
        except (ValidationError, ValueError):
            raise ServiceError("provider_invalid") from None
        document = opening_title(plan.document, source_text)
        include_title = include_conversion_title(plan.document, source_text)
        content = word.build(document, include_title=include_title)
        try:
            if not inspect_word_content(document, content, include_title=include_title)["passed"]:
                raise ValueError("native Word content mismatch")
        except Exception:
            raise ServiceError("pdf_text_unreadable") from None
        artifact = self.runtime.storage.save(
            "result.docx",
            content,
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
        preview = tr("pdf_to_word_preview", title=plan.document.title, pages=source.page_count)
        return Result(
            preview=preview,
            preview_localizations=translations(
                "pdf_to_word_preview", title=plan.document.title, pages=source.page_count
            ),
            artifacts=[artifact],
        )


SERVICE = PdfToWord
