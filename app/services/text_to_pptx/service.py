from decimal import Decimal

from app.core.i18n import tr
from app.services.base import BaseService, InputField, InputSchema, Result, ServiceError
from app.services.document_results import deck_pdf_result
from app.services.text_to_pptx.schema import Inputs
from app.skills.registry import PRESENTATION_PLANNING


class TextToPptx(BaseService):
    version = "9"
    worker_requirements = ("office_export", "presentation_export")
    slug = "text_to_pptx"
    menu_order = 40
    category = "documents"
    name_ar = tr("pptx_name")
    name_en = tr("pptx_name", "en")
    description_ar = tr("pptx_description")
    description_en = tr("pptx_description", "en")
    price_sar = Decimal("5.00")
    requires_ai = True
    enabled_by_default = False
    input_schema = InputSchema(
        fields=[
            InputField(
                name="slide_count",
                prompt_key="pptx_slide_count",
                required=False,
                max_length=4,
                single_line=True,
                skip_key="pptx_slide_count_auto",
            ),
            InputField(name="text", prompt_key="pptx_text"),
        ]
    )

    @classmethod
    def needs_ai(cls, inputs):
        Inputs.parse(inputs)
        return "__continuation" not in inputs

    async def run(self, inputs):
        values = Inputs.parse(inputs)
        continuation = inputs.get("__continuation")
        plan = await PRESENTATION_PLANNING.run(
            values,
            ai=None if "__continuation" in inputs else self.runtime.ai,
            resume="__continuation" in inputs,
            continuation=continuation,
        )
        if plan.missing_information:
            raise ServiceError("needs_information")
        reviews = {}
        for lang in ("ar", "en"):
            preview = tr(
                "pptx_preview",
                lang,
                slides=len(plan.deck.slides),
                title=plan.deck.slides[0].title,
            )
            tables = sum(slide.table is not None for slide in plan.deck.slides)
            if tables:
                preview += "\n" + tr("pptx_tables_preview", lang, tables=tables)
            preview = preview[:1400]
            reviews[lang] = preview
        preview = reviews["ar"]
        if plan.ambiguous and not continuation:
            return Result(
                preview=tr("ambiguous_preview", question=plan.question, preview=preview),
                preview_localizations={
                    lang: tr("ambiguous_preview", lang, question=plan.question, preview=review)
                    for lang, review in reviews.items()
                },
                needs_confirmation=True,
                continuation=plan.model_dump(mode="json"),
            )
        return await deck_pdf_result(self.runtime, plan.deck, reviews=reviews)


SERVICE = TextToPptx
